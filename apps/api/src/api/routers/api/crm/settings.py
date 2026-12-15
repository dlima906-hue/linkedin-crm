"""App settings: pitch, sender name, test mode and the daily sending cap."""

from datetime import datetime
from typing import Annotated

from db.accessors import app_settings as accessor
from db.engine import get_session_maker
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class SettingsOut(BaseModel):
    pitch: str
    sender_name: str
    test_mode: bool
    test_email: str | None
    daily_cap: int
    updated_at: datetime


class SettingsPatch(BaseModel):
    pitch: str | None = None
    sender_name: str | None = None
    test_mode: bool | None = None
    test_email: EmailStr | None = None
    daily_cap: int | None = None


async def _session() -> AsyncSession:
    session = get_session_maker()()
    try:
        yield session
    finally:
        await session.close()


SessionDep = Annotated[AsyncSession, Depends(_session)]


def _out(settings) -> SettingsOut:
    return SettingsOut(
        pitch=settings.pitch,
        sender_name=settings.sender_name,
        test_mode=settings.test_mode,
        test_email=settings.test_email,
        daily_cap=settings.daily_cap,
        updated_at=settings.updated_at,
    )


@router.get("", operation_id="get_settings", summary="Read the outreach settings")
async def get_settings(session: SessionDep) -> SettingsOut:
    settings = await accessor.get_or_create(session)
    return _out(settings)


@router.put("", operation_id="update_settings", summary="Update the outreach settings")
async def update_settings(patch: SettingsPatch, session: SessionDep) -> SettingsOut:
    settings = await accessor.get_or_create(session)
    fields = patch.model_dump(exclude_none=True)
    if (
        fields.get("test_mode") is False
        and not settings.test_email
        and not fields.get("test_email")
    ):
        raise HTTPException(
            status_code=400,
            detail="Defina um e-mail de teste antes de desativar o modo de teste",
        )
    if "daily_cap" in fields and not 1 <= fields["daily_cap"] <= 100:
        raise HTTPException(
            status_code=422, detail="O limite diario deve ficar entre 1 e 100"
        )
    settings = await accessor.update(session, settings, **fields)
    return _out(settings)
