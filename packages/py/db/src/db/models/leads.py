"""The ``leads`` table: one CRM prospect, imported from a LinkedIn CSV export or typed by hand."""

import uuid
from datetime import datetime

import sqlalchemy as sa
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(sa.timezone.utc)


class Lead(SQLModel, table=True):
    __tablename__ = "leads"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    name: str = Field(nullable=False)
    title: str | None = Field(default=None, nullable=True)
    company: str | None = Field(default=None, nullable=True)
    email: str | None = Field(default=None, nullable=True, index=True)
    linkedin_url: str | None = Field(default=None, nullable=True, index=True)
    location: str | None = Field(default=None, nullable=True)
    raw: dict = Field(
        default_factory=dict, sa_column=sa.Column(sa.JSON, nullable=False, default=dict)
    )
    stage: str = Field(default="novo", nullable=False, index=True)
    notes: str | None = Field(default=None, nullable=True)
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_column=sa.Column(
            sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column=sa.Column(
            sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
