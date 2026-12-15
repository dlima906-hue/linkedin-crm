"""The ``email_log`` table: one outreach email the workflow generated and (tried to) send."""

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlmodel import Field, SQLModel

from db.models.leads import utcnow


class EmailLog(SQLModel, table=True):
    __tablename__ = "email_log"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    lead_id: uuid.UUID = Field(foreign_key="leads.id", nullable=False, index=True)
    to_address: str = Field(nullable=False)
    subject: str = Field(nullable=False)
    body: str = Field(nullable=False)
    status: str = Field(nullable=False, index=True)
    test_mode: bool = Field(default=False, nullable=False)
    error: str | None = Field(default=None, nullable=True)
    sent_at: datetime = Field(
        default_factory=utcnow,
        sa_column=sa.Column(
            sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
