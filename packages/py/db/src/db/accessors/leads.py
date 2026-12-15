"""Reads and writes for the ``leads`` table."""

import uuid

import sqlalchemy as sa
from sqlalchemy import func, select

from db.models.leads import Lead, utcnow

STAGES = ("novo", "contactar", "contactado", "respondeu", "reuniao", "ganho", "perdido")


def valid_stage(stage: str) -> bool:
    return stage in STAGES


async def list_leads(session, stage: str | None = None) -> list[Lead]:
    query = select(Lead).order_by(Lead.created_at.desc())
    if stage is not None:
        query = query.where(Lead.stage == stage)
    return list((await session.execute(query)).scalars().all())


async def get_lead(session, lead_id: uuid.UUID) -> Lead | None:
    return (
        await session.execute(select(Lead).where(Lead.id == lead_id))
    ).scalar_one_or_none()


async def find_duplicate(
    session, email: str | None, linkedin_url: str | None
) -> Lead | None:
    query = select(Lead)
    conditions = []
    if email:
        conditions.append(func.lower(Lead.email) == email.lower())
    if linkedin_url:
        conditions.append(func.lower(Lead.linkedin_url) == linkedin_url.lower())
    if not conditions:
        return None
    query = query.where(sa.or_(*conditions))
    return (await session.execute(query.limit(1))).scalar_one_or_none()


async def create_lead(session, **fields) -> Lead:
    lead = Lead(**fields)
    session.add(lead)
    await session.commit()
    await session.refresh(lead)
    return lead


async def update_lead(session, lead: Lead, **fields) -> Lead:
    for key, value in fields.items():
        setattr(lead, key, value)
    lead.updated_at = utcnow()
    session.add(lead)
    await session.commit()
    await session.refresh(lead)
    return lead


async def count_by_stage(session) -> dict[str, int]:
    rows = (
        await session.execute(select(Lead.stage, func.count()).group_by(Lead.stage))
    ).all()
    counts = {stage: 0 for stage in STAGES}
    for stage, count in rows:
        counts[stage] = count
    return counts
