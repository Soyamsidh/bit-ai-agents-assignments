"""Live checks against the Nexus API. These make real, billable requests.

Run them after you set NEXUS_API_KEY and NEXUS_MODEL in .env:

    pytest -m nexus

They are excluded from a plain `pytest` run, and they fail (not skip) when the
Nexus settings are missing, because the assignment requires a working connection.
"""

from __future__ import annotations

import os
from dataclasses import replace
from urllib.parse import urlparse

import pytest
from helpers import PRIYA, RAVI, TODAY

from support_agent.app import build_app
from support_agent.config import PROJECT_ROOT, Settings
from support_agent.llm.base import LLMError
from support_agent.llm.nexus_client import DEFAULT_BASE_URL, NexusClient

pytestmark = pytest.mark.nexus


@pytest.fixture
def nexus_settings(tmp_path) -> Settings:  # type: ignore[no-untyped-def]
    settings = Settings.from_env(PROJECT_ROOT)  # loads .env
    if not os.getenv("NEXUS_API_KEY") or not os.getenv("NEXUS_MODEL"):
        pytest.fail("Set NEXUS_API_KEY and NEXUS_MODEL in .env (see README, section 1).")
    return replace(
        settings,
        llm_provider="nexus",
        faults="",
        memory_db=str(tmp_path / "memory.db"),
        log_dir=tmp_path / "logs",
        today=TODAY,
    )


def test_client_points_at_the_nexus_api(nexus_settings: Settings) -> None:
    client = NexusClient()
    expected = urlparse(DEFAULT_BASE_URL).netloc
    assert urlparse(client.endpoint).netloc == expected, "NEXUS_BASE_URL must be the Nexus API"
    assert client.endpoint.endswith("/chat/completions")
    assert "/v1/" not in client.endpoint


def test_nexus_answers_a_simple_request(nexus_settings: Settings) -> None:
    try:
        response = NexusClient().complete(
            "Reply with one short sentence.",
            [{"role": "user", "content": "Say hello to a BIT student."}],
            [],
        )
    except LLMError as exc:
        pytest.fail(f"Nexus request failed: {exc}")
    assert (response.text or "").strip(), "Nexus returned an empty reply"
    assert response.response_id, "Nexus responses carry an id; none was returned"


def test_agent_calls_a_record_tool_through_nexus(nexus_settings: Settings, tmp_path) -> None:  # type: ignore[no-untyped-def]
    app = build_app(nexus_settings, log_dir=tmp_path / "logs", today=TODAY)
    session = app.agent.new_session(PRIYA)

    result = app.agent.run_turn(session, "How much in fees do I still owe this semester?")

    assert "check_fee_status" in result.tools_used
    trace = app.tracer.records[-1]
    assert trace["llm"]["provider"] == "nexus"
    llm_calls = [e for e in trace["events"] if e["type"] == "llm_call"]
    assert llm_calls and all(e.get("response_id") for e in llm_calls)


def test_agent_searches_policy_through_nexus(nexus_settings: Settings, tmp_path) -> None:  # type: ignore[no-untyped-def]
    app = build_app(nexus_settings, log_dir=tmp_path / "logs", today=TODAY)
    session = app.agent.new_session(RAVI)

    result = app.agent.run_turn(
        session, "What is the minimum attendance I need to be allowed to write semester exams?"
    )

    assert "search_policy" in result.tools_used
    assert result.reply.strip()
