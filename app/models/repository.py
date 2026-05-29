from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import String, Text, Integer, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class Repository(Base):
    """
    SQLAlchemy ORM model representing the 'repositories' table.
    Stores metadata related to tracked GitHub repositories.
    """
    __tablename__ = "repositories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    github_id: Mapped[int] = mapped_column(Integer, unique=True, index=True, nullable=False)
    repository_name: Mapped[str] = mapped_column(String(255), nullable=False)
    owner_name: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    html_url: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    language: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    stars_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    forks_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    open_issues_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    watchers_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    default_branch: Mapped[str] = mapped_column(String(100), default="main", server_default="main", nullable=False)
    
    # Timezone-aware DateTime fields
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )

    def __repr__(self) -> str:
        return f"<Repository id={self.id} full_name='{self.full_name}' stars={self.stars_count}>"
