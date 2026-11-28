"""ScanConfiguration ORM model."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ScanConfiguration(Base):
    __tablename__ = "scan_configurations"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    authorization_confirmed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    approved_hosts: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    selected_categories: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    request_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    rate_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    timeout: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    project = relationship("Project", back_populates="scan_configurations")

    def __repr__(self) -> str:
        return f"<ScanConfiguration(id={self.id}, project_id={self.project_id})>"
