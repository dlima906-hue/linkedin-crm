"""Unit tests for the outreach workflow's pure decision logic and prompt building."""

from worker.workflows.outreach import (
    MODEL,
    OutreachContext,
    build_messages,
    decide,
    pick_send_tool,
)


def make_context(**overrides) -> OutreachContext:
    base = {
        "lead": {
            "name": "Ana Maria",
            "title": "CTO",
            "company": "Acme",
            "email": "ana@exemplo.com",
            "location": "São Paulo",
        },
        "pitch": "Automatizamos prospecção.",
        "sender_name": "Danilo",
        "daily_cap": 20,
        "sent_today": 0,
        "already_contacted": False,
    }
    base.update(overrides)
    return OutreachContext(**base)


def test_ready_lead_is_sent_to_its_own_email() -> None:
    decision = decide(make_context(), test_mode=False, test_email=None)
    assert decision.status == "send"
    assert decision.to_address == "ana@exemplo.com"


def test_test_mode_sends_to_the_test_email() -> None:
    decision = decide(make_context(), test_mode=True, test_email="eu@meu.com")
    assert decision.status == "send"
    assert decision.to_address == "eu@meu.com"


def test_lead_without_email_is_skipped() -> None:
    context = make_context(lead={"name": "X", "email": None})
    assert decide(context, test_mode=False, test_email=None).status == "skip_no_email"


def test_already_contacted_lead_is_never_emailed_twice() -> None:
    assert decide(
        make_context(already_contacted=True), test_mode=False, test_email=None
    ).status == ("skip_already_contacted")


def test_daily_cap_stops_sending() -> None:
    assert (
        decide(make_context(sent_today=20), test_mode=False, test_email=None).status
        == "skip_cap"
    )
    assert (
        decide(make_context(sent_today=19), test_mode=False, test_email=None).status
        == "send"
    )


def test_test_mode_without_test_email_is_skipped() -> None:
    assert (
        decide(make_context(), test_mode=True, test_email=None).status
        == "skip_no_settings_email"
    )


def test_messages_use_only_real_lead_data() -> None:
    messages = build_messages(make_context())
    system, user = messages[0].content, messages[1].content
    assert "nunca invente" in system
    assert "Danilo" in system
    assert "Ana Maria" in user
    assert "CTO" in user
    assert "Acme" in user


def test_model_is_mistral_small() -> None:
    assert MODEL == "mistral-small-latest"


def test_pick_send_tool_prefers_known_names() -> None:
    assert pick_send_tool(["send-email", "search"]) == "send-email"
    assert pick_send_tool(["search", "gmail_send_email"]) == "gmail_send_email"


def test_pick_send_tool_falls_back_to_heuristic() -> None:
    assert pick_send_tool(["list-labels", "send-message"]) == "send-message"


def test_pick_send_tool_fails_loud_on_nothing_matching() -> None:
    try:
        pick_send_tool(["list-labels", "search"])
    except RuntimeError as error:
        assert "gmail" in str(error)
    else:
        raise AssertionError("should have raised")
