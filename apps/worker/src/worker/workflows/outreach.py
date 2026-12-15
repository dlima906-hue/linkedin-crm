"""Outreach workflow: generate a personalized email for a lead with a model, send it via Gmail,
record the result and advance the lead's stage.

Runs as the deployment (no user session), so the Gmail credential must be shared at workspace
scope. Dedupe (a lead is only contacted once) and the daily sending cap protect the sender.
"""

import uuid
from typing import Any, Literal

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai import (
    ChatCompletionRequest,
    SystemMessage,
    UserMessage,
    chat_parse_to_model,
    get_mistral_client,
)
from mistralai.workflows.plugins.mistralai.connectors import (
    ToolCallClient,
    connector,
    uses_connectors,
)
from mistralai.workflows.plugins.mistralai.connectors.run_as import RunAs
from pydantic import BaseModel

with workflows.workflow.unsafe.imports_passed_through():
    from db import get_session_maker
    from db.accessors import app_settings as app_settings_accessor
    from db.accessors import email_log as email_log_accessor
    from db.accessors import leads as leads_accessor

gmail = connector("gmail", run_as="deployment")

WORKFLOW_NAME = "outreach"
MODEL = "mistral-small-latest"
SEND_TOOL_CANDIDATES = (
    "send-email",
    "send_email",
    "gmail-send-email",
    "send_message",
    "gmail_send_email",
)


class OutreachInput(BaseModel):
    lead_id: str
    test_mode: bool = False
    test_email: str | None = None


class EmailDraft(BaseModel):
    subject: str
    body: str


class OutreachDecision(BaseModel):
    status: Literal[
        "send",
        "skip_no_email",
        "skip_already_contacted",
        "skip_cap",
        "skip_no_settings_email",
    ]
    to_address: str | None = None


class OutreachContext(BaseModel):
    lead: dict[str, Any]
    pitch: str
    sender_name: str
    daily_cap: int
    sent_today: int
    already_contacted: bool


class OutreachResult(BaseModel):
    status: Literal["sent", "failed", "skipped"]
    detail: str | None = None
    subject: str | None = None
    to_address: str | None = None


def build_messages(context: OutreachContext) -> list:
    lead = context.lead
    lines = [f"Nome: {lead.get('name', 'N/A')}"]
    for key, label in (
        ("title", "Cargo"),
        ("company", "Empresa"),
        ("location", "Localizacao"),
    ):
        if lead.get(key):
            lines.append(f"{label}: {lead[key]}")
    pitch = context.pitch or "Apresente brevemente a proposta de valor do remetente."
    return [
        SystemMessage(
            content=(
                "Voce escreve um e-mail de prospeccao curto e direto em portugues. "
                "Use APENAS os dados fornecidos sobre o lead: nunca invente informacao. "
                "Maximo 120 palavras no corpo. Sem placeholders entre colchetes. "
                f"Assine com o nome do remetente: {context.sender_name or 'Equipe comercial'}. "
                f"Proposta do remetente: {pitch}"
            )
        ),
        UserMessage(content="\n".join(lines)),
    ]


def decide(
    context: OutreachContext, test_mode: bool, test_email: str | None
) -> OutreachDecision:
    if not context.lead.get("email"):
        return OutreachDecision(status="skip_no_email")
    if context.already_contacted:
        return OutreachDecision(status="skip_already_contacted")
    if context.sent_today >= context.daily_cap:
        return OutreachDecision(status="skip_cap")
    if test_mode and not test_email:
        return OutreachDecision(status="skip_no_settings_email")
    to_address = test_email if test_mode else context.lead["email"]
    return OutreachDecision(status="send", to_address=to_address)


def pick_send_tool(tools: list[str]) -> str:
    for candidate in SEND_TOOL_CANDIDATES:
        if candidate in tools:
            return candidate
    for name in tools:
        if "send" in name.lower():
            return name
    raise RuntimeError(f"Nenhuma tool de envio encontrada no conector gmail: {tools}")


@workflows.activity(name="outreach-load", retry_policy_max_attempts=3)
async def load_outreach_context(lead_id: str) -> OutreachContext:
    session = get_session_maker()()
    try:
        lead = await leads_accessor.get_lead(session, uuid.UUID(lead_id))
        if lead is None:
            raise ValueError(f"Lead {lead_id} nao encontrado")
        settings = await app_settings_accessor.get_or_create(session)
        already_contacted = await email_log_accessor.lead_was_contacted(
            session, lead.id
        )
        sent_today = await email_log_accessor.count_sent_today(session)
    finally:
        await session.close()
    return OutreachContext(
        lead={
            "name": lead.name,
            "title": lead.title,
            "company": lead.company,
            "email": lead.email,
            "location": lead.location,
        },
        pitch=settings.pitch,
        sender_name=settings.sender_name,
        daily_cap=settings.daily_cap,
        sent_today=sent_today,
        already_contacted=already_contacted,
    )


@workflows.activity(name="outreach-generate-email", retry_policy_max_attempts=3)
async def generate_email(context: OutreachContext) -> EmailDraft:
    request = ChatCompletionRequest(model=MODEL, messages=build_messages(context))
    return await chat_parse_to_model(EmailDraft, request)


@workflows.activity(name="outreach-send-email", retry_policy_max_attempts=1)
async def send_email(
    to_address: str, subject: str, body: str, client: ToolCallClient = Depends(gmail)
) -> None:
    """Discover the Gmail connector's send tool at call time, then send. Discovery runs on every
    send on purpose: a connector update can rename tools, and a cached guess would fail louder
    later."""
    mistral_client = await get_mistral_client(run_as=RunAs.DEPLOYMENT)
    listed = await mistral_client.beta.connectors.list_tools_async(
        connector_id_or_name="gmail"
    )
    tool_names = [tool.name for tool in listed]
    tool_name = pick_send_tool(tool_names)
    result = await client.call_tool(
        tool_name=tool_name,
        arguments={"to": to_address, "subject": subject, "body": body},
    )
    if isinstance(result, dict) and result.get("isError"):
        text = " ".join(
            str(part.get("text", ""))
            for part in result.get("content", [])
            if isinstance(part, dict)
        ).strip()
        raise RuntimeError(f"O Gmail recusou o envio: {text or result}")


@workflows.activity(name="outreach-record", retry_policy_max_attempts=1)
async def record_outcome(
    lead_id: str,
    to_address: str,
    subject: str,
    body: str,
    status: str,
    test_mode: bool,
    error: str | None,
) -> None:
    session = get_session_maker()()
    try:
        await email_log_accessor.record_email(
            session,
            lead_id=uuid.UUID(lead_id),
            to_address=to_address,
            subject=subject,
            body=body,
            status=status,
            test_mode=test_mode,
            error=error,
        )
        if status == "sent":
            lead = await leads_accessor.get_lead(session, uuid.UUID(lead_id))
            if lead is not None and lead.stage in ("novo", "contactar"):
                await leads_accessor.update_lead(session, lead, stage="contactado")
    finally:
        await session.close()


@workflows.workflow.define(name=WORKFLOW_NAME)
@uses_connectors(gmail)
class OutreachWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, data: OutreachInput) -> OutreachResult:
        context = await load_outreach_context(data.lead_id)
        decision = decide(context, data.test_mode, data.test_email)
        if decision.status != "send":
            return OutreachResult(status="skipped", detail=decision.status)
        draft = await generate_email(context)
        assert decision.to_address is not None
        await send_email(decision.to_address, draft.subject, draft.body)
        await record_outcome(
            data.lead_id,
            decision.to_address,
            draft.subject,
            draft.body,
            "sent",
            data.test_mode,
            None,
        )
        return OutreachResult(
            status="sent", subject=draft.subject, to_address=decision.to_address
        )
