"""Reads and writes for the ``email_log`` table: the audit trail of every outreach email."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy import func, select

from db.models.email_log import EmailLog
from db.models.leads import utcnow


async def record_email(session, **fields) -> EmailLog:
    entry = EmailLog(**fields)
    session.add(entry)
    await session.commit()
    await session.refresh(entry)
    return entry


async def emails_for_lead(session, lead_id: uuid.UUID) -> list[EmailLog]:
    query = (
        select(EmailLog)
        .where(EmailLog.lead_id == lead_id)
        .order_by(EmailLog.sent_at.desc())
    )
    return list((await session.execute(query)).scalars().all())


async def count_sent_since(session, since: datetime) -> int:
    query = (
        select(func.count())
        .select_from(EmailLog)
        .where(
            EmailLog.status == "sent",
            EmailLog.test_mode.is_(False),
            EmailLog.sent_at >= since,
        )
    )
    return (await session.execute(query)).scalar_one()


async def count_sent_today(session, now: datetime | None = None) -> int:
    moment = now or utcnow()
    start_of_day = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return await count_sent_since(session, start_of_day)


async def lead_was_contacted(session, lead_id: uuid.UUID) -> bool:
    query = (
        select(func.count())
        .select_from(EmailLog)
        .where(EmailLog.lead_id == lead_id, EmailLog.status.in_(("sent", "failed")))
    )
    return (await session.execute(query)).scalar_one() > 0


async def count_failed_recent(
    session, lead_id: uuid.UUID, window: timedelta = timedelta(hours=1)
) -> int:
    query = (
        select(func.count())
        .select_from(EmailLog)
        .where(
            EmailLog.lead_id == lead_id,
            EmailLog.status == "failed",
            EmailLog.sent_at >= utcnow() - window,
        )
    )
    return (await session.execute(query)).scalar_one()
