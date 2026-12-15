"""The ``app_settings`` singleton row (``id = 1``): pitch, test mode and sending limits."""

from datetime import datetime

import sqlalchemy as sa
from sqlmodel import Field, SQLModel

from db.models.leads import utcnow

DEFAULT_DAILY_CAP = 20


class AppSettings(SQLModel, table=True):
    __tablename__ = "app_settings"

    id: int = Field(default=1, primary_key=True)
    pitch: str = Field(default="", nullable=False)
    sender_name: str = Field(default="", nullable=False)
    test_mode: bool = Field(default=True, nullable=False)
    test_email: str | None = Field(default=None, nullable=True)
    daily_cap: int = Field(default=DEFAULT_DAILY_CAP, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column=sa.Column(
            sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
