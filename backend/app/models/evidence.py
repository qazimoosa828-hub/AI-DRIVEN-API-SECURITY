"""ScanEvidence ORM model."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ScanEvidence(Base):
    __tablename__ = "scan_evidence"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    test_case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_metadata: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    response_metadata: Mapped[dict] = mapped_column(JSON, nullable=True, default=dict)
    response_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    evidence_summary: Mapped[str] = mapped_column(Text, nullable=True, default="")
    evidence_strength: Mapped[str] = mapped_column(
        String(20), nullable=False, default="low"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    test_case = relationship("TestCase", back_populates="evidence")

    def __repr__(self) -> str:
        return f"<ScanEvidence(id={self.id}, strength={self.evidence_strength})>"
