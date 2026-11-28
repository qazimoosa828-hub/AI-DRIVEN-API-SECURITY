"""ScanVulnerabilityDetection ORM model for scan detection history."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, DateTime, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ScanVulnerabilityDetection(Base):
    __tablename__ = "scan_vulnerability_detections"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    scan_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    vulnerability_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("vulnerabilities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_case_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("test_cases.id", ondelete="SET NULL"), nullable=True, index=True
    )
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    evidence_summary: Mapped[str] = mapped_column(Text, nullable=True, default="")
    request_metadata: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    response_metadata: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    response_hash: Mapped[str] = mapped_column(String(64), nullable=True, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint("scan_id", "vulnerability_id", name="uq_scan_vulnerability"),
    )

    # Relationships
    scan = relationship("Scan", back_populates="detections")
    vulnerability = relationship("Vulnerability", back_populates="detections")

    def __repr__(self) -> str:
        return f"<ScanVulnerabilityDetection(scan_id={self.scan_id}, vuln_id={self.vulnerability_id})>"
