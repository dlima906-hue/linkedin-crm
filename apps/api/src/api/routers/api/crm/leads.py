"""Leads: CSV import, the funnel board and the outreach trigger."""

import uuid
from datetime import datetime

from db.accessors import app_settings as app_settings_accessor
from db.accessors import email_log as email_log_accessor
from db.accessors import leads as leads_accessor
from db.engine import get_session_maker
from env.workflows import env as workflows_env
from fastapi import APIRouter, HTTPException, UploadFile
from mistralai_capabilities.workflows.client import get_client
from pydantic import BaseModel
from worker.workflows.outreach import WORKFLOW_NAME, OutreachInput

from api.importing import parse_linkedin_csv

router = APIRouter()


class LeadOut(BaseModel):
    id: uuid.UUID
    name: str
    title: str | None
    company: str | None
    email: str | None
    linkedin_url: str | None
    location: str | None
    stage: str
    notes: str | None
    created_at: datetime
    updated_at: datetime


class EmailLogOut(BaseModel):
    id: uuid.UUID
    to_address: str
    subject: str
    status: str
    test_mode: bool
    error: str | None
    sent_at: datetime


class LeadDetail(LeadOut):
    emails: list[EmailLogOut]


class LeadListResponse(BaseModel):
    leads: list[LeadOut]
    counts: dict[str, int]


class ImportResponse(BaseModel):
    created: int
    duplicates: int
    invalid: int


class LeadPatch(BaseModel):
    stage: str | None = None
    notes: str | None = None


class ContactResponse(BaseModel):
    execution_id: str
    test_mode: bool
    to_address: str


def _lead_out(lead) -> LeadOut:
    return LeadOut(
        id=lead.id,
        name=lead.name,
        title=lead.title,
        company=lead.company,
        email=lead.email,
        linkedin_url=lead.linkedin_url,
        location=lead.location,
        stage=lead.stage,
        notes=lead.notes,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )


@router.post(
    "/import",
    operation_id="import_leads_csv",
    summary="Import leads from a LinkedIn CSV export",
)
async def import_csv(file: UploadFile) -> ImportResponse:
    raw = await file.read()
    try:
        rows = parse_linkedin_csv(raw.decode("utf-8-sig", errors="replace"))
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"CSV invalido: {error}") from error
    session = get_session_maker()()
    created = duplicates = 0
    try:
        for row in rows:
            duplicate = await leads_accessor.find_duplicate(
                session, row["email"], row["linkedin_url"]
            )
            if duplicate is not None:
                duplicates += 1
                continue
            await leads_accessor.create_lead(session, **row)
            created += 1
    finally:
        await session.close()
    return ImportResponse(created=created, duplicates=duplicates, invalid=0)


@router.get(
    "",
    operation_id="list_leads",
    summary="List leads, optionally by stage, with stage counts",
)
async def list_leads(stage: str | None = None) -> LeadListResponse:
    session = get_session_maker()()
    try:
        leads = await leads_accessor.list_leads(session, stage)
        counts = await leads_accessor.count_by_stage(session)
    finally:
        await session.close()
    return LeadListResponse(leads=[_lead_out(lead) for lead in leads], counts=counts)


@router.get(
    "/{lead_id}", operation_id="get_lead", summary="One lead with its email history"
)
async def get_lead(lead_id: uuid.UUID) -> LeadDetail:
    session = get_session_maker()()
    try:
        lead = await leads_accessor.get_lead(session, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail="Lead nao encontrado")
        emails = await email_log_accessor.emails_for_lead(session, lead_id)
    finally:
        await session.close()
    detail = LeadDetail(
        **_lead_out(lead).model_dump(),
        emails=[
            EmailLogOut(
                id=email.id,
                to_address=email.to_address,
                subject=email.subject,
                status=email.status,
                test_mode=email.test_mode,
                error=email.error,
                sent_at=email.sent_at,
            )
            for email in emails
        ],
    )
    return detail


@router.patch(
    "/{lead_id}",
    operation_id="update_lead",
    summary="Move a lead's stage or edit its notes",
)
async def update_lead(lead_id: uuid.UUID, patch: LeadPatch) -> LeadOut:
    if patch.stage is not None and not leads_accessor.valid_stage(patch.stage):
        raise HTTPException(status_code=422, detail=f"Estagio invalido: {patch.stage}")
    session = get_session_maker()()
    try:
        lead = await leads_accessor.get_lead(session, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail="Lead nao encontrado")
        fields: dict[str, str | None] = {}
        if patch.stage is not None:
            fields["stage"] = patch.stage
        if patch.notes is not None:
            fields["notes"] = patch.notes
        lead = await leads_accessor.update_lead(session, lead, **fields)
    finally:
        await session.close()
    return _lead_out(lead)


@router.post(
    "/{lead_id}/contact",
    operation_id="contact_lead",
    summary="Start the outreach workflow for one lead",
)
async def contact_lead(lead_id: uuid.UUID) -> ContactResponse:
    session = get_session_maker()()
    try:
        lead = await leads_accessor.get_lead(session, lead_id)
        if lead is None:
            raise HTTPException(status_code=404, detail="Lead nao encontrado")
        settings = await app_settings_accessor.get_or_create(session)
    finally:
        await session.close()
    if not lead.email:
        raise HTTPException(
            status_code=400,
            detail="Lead sem e-mail: complete o e-mail antes de contactar",
        )
    if settings.test_mode and not settings.test_email:
        raise HTTPException(
            status_code=400,
            detail="Modo de teste ativo sem e-mail de teste configurado",
        )
    client = await get_client()
    outreach_input = OutreachInput(
        lead_id=str(lead.id),
        test_mode=settings.test_mode,
        test_email=settings.test_email,
    )
    execution = await client.workflows.execute_workflow_async(
        workflow_identifier=WORKFLOW_NAME,
        input=outreach_input.model_dump(mode="json"),
        deployment_name=workflows_env.deployment_name,
    )
    return ContactResponse(
        execution_id=execution.execution_id,
        test_mode=settings.test_mode,
        to_address=settings.test_email if settings.test_mode else lead.email,
    )
