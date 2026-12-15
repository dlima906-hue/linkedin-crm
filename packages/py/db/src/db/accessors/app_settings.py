"""Reads and writes for the ``app_settings`` singleton row."""

from sqlalchemy import select

from db.models.app_settings import DEFAULT_DAILY_CAP, AppSettings
from db.models.leads import utcnow

SETTINGS_ID = 1


async def get_or_create(session) -> AppSettings:
    settings = (
        await session.execute(select(AppSettings).where(AppSettings.id == SETTINGS_ID))
    ).scalar_one_or_none()
    if settings is None:
        settings = AppSettings(id=SETTINGS_ID, daily_cap=DEFAULT_DAILY_CAP)
        session.add(settings)
        await session.commit()
        await session.refresh(settings)
    return settings


async def update(session, settings: AppSettings, **fields) -> AppSettings:
    for key, value in fields.items():
        setattr(settings, key, value)
    settings.updated_at = utcnow()
    session.add(settings)
    await session.commit()
    await session.refresh(settings)
    return settings
