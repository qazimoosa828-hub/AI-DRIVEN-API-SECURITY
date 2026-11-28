"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.exceptions import AppException
from app.database.base import Base
from app.database.session import engine
from app.models import (  # noqa: F401  — import so tables are registered
    User, Project, APIEndpoint, ScanConfiguration,
    Scan, TestCase, ScanEvidence, Vulnerability, Report, AuditLog,
)

from app.api.routes.auth import router as auth_router
from app.api.routes.projects import router as projects_router
from app.api.routes.discovery import router as discovery_router
from app.api.routes.scans import router as scans_router
from app.api.routes.vulnerabilities import router as vulnerabilities_router
from app.api.routes.reports import router as reports_router
from app.api.routes.settings import router as settings_router


# Ensure database tables exist immediately on import/startup
Base.metadata.create_all(bind=engine)
os.makedirs("reports", exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    # Create reports directory
    os.makedirs("reports", exist_ok=True)
    # Reset any dangling scans from previous ungraceful server shutdowns
    try:
        from app.database.session import SessionLocal
        from datetime import datetime, timezone
        with SessionLocal() as db:
            orphaned = db.query(Scan).filter(Scan.status.in_(["testing", "pending"])).all()
            for s in orphaned:
                s.status = "failed"
                s.error_message = "Scan interrupted: Server was restarted."
                s.completed_at = datetime.now(timezone.utc)
            if orphaned:
                db.commit()
    except Exception:
        pass
    yield


app = FastAPI(
    title="API Security Assessment Platform",
    description="AI-Driven API Security Assessment and Vulnerability Detection System",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    openapi_url="/openapi.json",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost",
        "http://127.0.0.1",
        "http://api-security.local",
        "http://api-security.local:80",
        "http://api-security.local:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(AppException)
async def app_error_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    messages = []
    clean_errors = []
    for err in errors:
        msg = err.get("msg", "Invalid value")
        if msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        loc = [str(x) for x in err.get("loc", [])]
        field = loc[-1] if loc else "field"
        messages.append(f"{field}: {msg}")
        clean_errors.append({
            "field": field,
            "message": msg,
            "type": str(err.get("type", "validation_error")),
        })
    clean_message = "; ".join(messages) if messages else "Invalid request payload"
    return JSONResponse(
        status_code=422,
        content={"detail": clean_message, "errors": clean_errors},
    )


# Include routers
app.include_router(auth_router, prefix="/api")
app.include_router(projects_router, prefix="/api")
app.include_router(discovery_router, prefix="/api")
app.include_router(scans_router, prefix="/api")
app.include_router(vulnerabilities_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(settings_router, prefix="/api")


# Mount static files for reports
if os.path.isdir("reports"):
    app.mount("/reports", StaticFiles(directory="reports"), name="reports")


@app.get("/", tags=["Health"])
def root():
    return {"name": "API Security Assessment Platform", "version": "1.0.0", "status": "running"}


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok"}


@app.get("/api/dashboard/stats", tags=["Dashboard"])
def dashboard_stats(request: Request):
    """Get dashboard statistics for the current user."""
    from app.api.dependencies.auth import get_current_user
    from app.database.session import SessionLocal
    from sqlalchemy import func

    db = SessionLocal()
    try:
        # Try to get current user from token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return _empty_dashboard()

        from app.core.security import decode_access_token
        from jose import JWTError
        token = auth_header.replace("Bearer ", "")
        try:
            payload = decode_access_token(token)
            user_id = payload.get("sub")
        except (JWTError, Exception):
            return _empty_dashboard()

        if not user_id:
            return _empty_dashboard()

        from app.models.project import Project
        from app.models.scan import Scan
        from app.models.vulnerability import Vulnerability

        total_projects = db.query(func.count(Project.id)).filter(Project.user_id == user_id).scalar() or 0
        total_scans = db.query(func.count(Scan.id)).filter(Scan.user_id == user_id).scalar() or 0
        completed_scans = db.query(func.count(Scan.id)).filter(
            Scan.user_id == user_id, Scan.status == "completed"
        ).scalar() or 0
        running_scans = db.query(func.count(Scan.id)).filter(
            Scan.user_id == user_id, Scan.status.in_(["pending", "initializing", "discovering", "generating_tests", "testing", "analyzing", "generating_report"])
        ).scalar() or 0

        # Distinct unique vulnerability counts by severity & status (scoped to user projects)
        vuln_base = db.query(Vulnerability).join(Project, Vulnerability.project_id == Project.id).filter(Project.user_id == user_id)
        total_vulns = vuln_base.count()
        critical = vuln_base.filter(Vulnerability.severity == "critical").count()
        high = vuln_base.filter(Vulnerability.severity == "high").count()
        medium = vuln_base.filter(Vulnerability.severity == "medium").count()
        low = vuln_base.filter(Vulnerability.severity == "low").count()
        informational = vuln_base.filter(Vulnerability.severity == "informational").count()
        open_vulns = vuln_base.filter(Vulnerability.status.in_(["open", "confirmed", "reopened"])).count()
        fixed_vulns = vuln_base.filter(Vulnerability.status == "fixed").count()

        # Project-wise vulnerability and scan breakdown
        user_projects = db.query(Project).filter(Project.user_id == user_id).order_by(Project.created_at.desc()).all()
        project_stats = []
        for p in user_projects:
            p_scans = db.query(func.count(Scan.id)).filter(Scan.project_id == p.id).scalar() or 0
            p_vulns = db.query(Vulnerability).filter(Vulnerability.project_id == p.id)
            p_total = p_vulns.count()
            p_crit = p_vulns.filter(Vulnerability.severity == "critical").count()
            p_high = p_vulns.filter(Vulnerability.severity == "high").count()
            p_med = p_vulns.filter(Vulnerability.severity == "medium").count()
            p_low = p_vulns.filter(Vulnerability.severity == "low").count()
            p_open = p_vulns.filter(Vulnerability.status.in_(["open", "confirmed", "reopened"])).count()
            p_fixed = p_vulns.filter(Vulnerability.status == "fixed").count()

            project_stats.append({
                "project_id": p.id,
                "project_name": p.name,
                "base_url": p.base_url,
                "scans_count": p_scans,
                "unique_vulnerabilities": p_total,
                "critical": p_crit,
                "high": p_high,
                "medium": p_med,
                "low": p_low,
                "open": p_open,
                "fixed": p_fixed,
            })

        # Recent scans
        recent = db.query(Scan).filter(Scan.user_id == user_id).order_by(
            Scan.started_at.desc().nullslast()
        ).limit(5).all()

        recent_scans = []
        for s in recent:
            proj = db.query(Project).filter(Project.id == s.project_id).first()
            recent_scans.append({
                "id": s.id,
                "name": s.name,
                "project_name": proj.name if proj else "",
                "status": s.status,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                "findings_count": s.findings_count,
                "total_tests": s.total_tests,
                "completed_tests": s.completed_tests,
            })

        vuln_dist = []
        for sev, cnt in [("Critical", critical), ("High", high), ("Medium", medium), ("Low", low), ("Info", informational)]:
            if cnt > 0:
                vuln_dist.append({"name": sev, "value": cnt})

        # Recent unique vulnerabilities across user's projects
        recent_vulns_query = (
            db.query(Vulnerability, Project.name.label("project_name"))
            .join(Project, Vulnerability.project_id == Project.id)
            .filter(Project.user_id == user_id)
            .order_by(Vulnerability.last_seen.desc())
            .limit(6)
            .all()
        )
        recent_vulns = []
        for v, p_name in recent_vulns_query:
            recent_vulns.append({
                "id": v.id,
                "project_id": v.project_id,
                "project_name": p_name,
                "name": v.name,
                "severity": v.severity,
                "category": v.category,
                "endpoint_path": v.endpoint_path,
                "endpoint_method": v.endpoint_method,
                "detection_count": v.detection_count,
                "last_seen": v.last_seen.isoformat() if v.last_seen else None,
                "status": v.status,
            })

        return {
            "total_projects": total_projects,
            "total_scans": total_scans,
            "completed_scans": completed_scans,
            "running_scans": running_scans,
            "total_vulnerabilities": total_vulns,
            "critical_count": critical,
            "high_count": high,
            "medium_count": medium,
            "low_count": low,
            "informational_count": informational,
            "open_vulnerabilities": open_vulns,
            "fixed_vulnerabilities": fixed_vulns,
            "recent_scans": recent_scans,
            "recent_vulnerabilities": recent_vulns,
            "vulnerability_distribution": vuln_dist,
            "scan_activity": [],
            "project_stats": project_stats,
        }
    finally:
        db.close()


def _empty_dashboard():
    return {
        "total_projects": 0, "total_scans": 0, "completed_scans": 0,
        "running_scans": 0, "total_vulnerabilities": 0,
        "critical_count": 0, "high_count": 0, "medium_count": 0,
        "low_count": 0, "informational_count": 0,
        "open_vulnerabilities": 0, "fixed_vulnerabilities": 0,
        "recent_scans": [], "recent_vulnerabilities": [], "vulnerability_distribution": [],
        "scan_activity": [], "project_stats": [],
    }
