"""Background scan worker and progress tracking manager."""

import asyncio
import threading
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.scan import Scan
from app.security.engine import SecurityExecutionEngine


class ScanProgressTracker:
    """In-memory cache for live scan activity and progress monitoring."""

    _progress_data: dict[str, dict] = {}
    _running_tasks: dict[str, asyncio.Task] = {}

    @classmethod
    def set_progress(
        cls,
        scan_id: str,
        total: int,
        completed: int,
        activity: str,
        status: str = "testing",
        findings: int = 0,
    ):
        cls._progress_data[scan_id] = {
            "scan_id": scan_id,
            "status": status,
            "total_tests": total,
            "completed_tests": completed,
            "current_activity": activity,
            "findings_count": findings,
        }

    @classmethod
    def get_progress(cls, scan_id: str, db: Session) -> dict:
        if scan_id in cls._progress_data:
            return cls._progress_data[scan_id]

        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            return {
                "scan_id": scan_id,
                "status": "pending",
                "total_tests": 0,
                "completed_tests": 0,
                "current_activity": "Initializing",
                "findings_count": 0,
            }

        if scan.status in ("testing", "pending"):
            # Background worker thread is not actively tracking this scan (server was restarted or worker terminated)
            scan.status = "failed"
            scan.error_message = "Scan execution was interrupted."
            scan.completed_at = datetime.now(timezone.utc)
            db.commit()
            return {
                "scan_id": scan.id,
                "status": "failed",
                "total_tests": scan.total_tests,
                "completed_tests": scan.completed_tests,
                "current_activity": "Scan interrupted",
                "findings_count": scan.findings_count,
            }

        return {
            "scan_id": scan.id,
            "status": scan.status,
            "total_tests": scan.total_tests,
            "completed_tests": scan.completed_tests,
            "current_activity": "Scan completed" if scan.status == "completed" else "Assessment cancelled" if scan.status == "cancelled" else f"Assessment {scan.status}",
            "findings_count": scan.findings_count,
        }

    @classmethod
    def cancel_scan(cls, scan_id: str, db: Session) -> bool:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            return False

        scan.status = "cancelled"
        scan.completed_at = datetime.now(timezone.utc)
        db.commit()

        if scan_id in cls._progress_data:
            cls._progress_data[scan_id]["status"] = "cancelled"
            cls._progress_data[scan_id]["current_activity"] = "Assessment cancelled by user"

        return True


def run_scan_in_background(scan_id: str):
    """Entry point for running scan inside a background thread with its own DB session."""
    def _worker():
        db: Session = SessionLocal()
        try:
            ScanProgressTracker.set_progress(
                scan_id, 0, 0, "Initializing Security Execution Engine", "initializing", findings=0
            )

            def on_progress(sid: str, total: int, completed: int, activity: str, findings: int = 0):
                ScanProgressTracker.set_progress(
                    sid, total, completed, activity, "testing", findings=findings
                )

            engine = SecurityExecutionEngine(db)
            asyncio.run(engine.execute_scan(scan_id, progress_callback=on_progress))

            # Retain final metrics in progress tracker
            scan = db.query(Scan).filter(Scan.id == scan_id).first()
            if scan:
                ScanProgressTracker.set_progress(
                    scan_id,
                    scan.total_tests,
                    scan.completed_tests,
                    f"Assessment {scan.status}",
                    scan.status,
                    findings=scan.findings_count,
                )
        except Exception as e:
            try:
                db.rollback()
                scan = db.query(Scan).filter(Scan.id == scan_id).first()
                if scan:
                    scan.status = "failed"
                    scan.error_message = str(e)
                    scan.completed_at = datetime.now(timezone.utc)
                    db.commit()
            except Exception:
                pass
            ScanProgressTracker.set_progress(scan_id, 0, 0, f"Error: {str(e)}", "failed")
        finally:
            db.close()

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()
