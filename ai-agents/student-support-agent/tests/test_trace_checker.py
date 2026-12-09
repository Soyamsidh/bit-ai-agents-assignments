"""The trace checker (scripts/check_traces.py) accepts real Nexus runs and rejects others."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from support_agent.config import PROJECT_ROOT

spec = importlib.util.spec_from_file_location(
    "check_traces", PROJECT_ROOT / "scripts" / "check_traces.py"
)
check_traces = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_traces)  # type: ignore[union-attr]

HOST = "nexusapi.navigatelabs.ai"
NEXUS = {"provider": "nexus", "model": "m", "endpoint": f"https://{HOST}/chat/completions"}


def trace(*events: dict, llm: dict | None = None, **extra) -> dict:  # type: ignore[type-arg]
    llm_call = {"type": "llm_call", "response_id": "resp-1"}
    return {"llm": llm or NEXUS, "events": [llm_call, *events], "status": "answered",
            "final_reply": "ok", "user_input": "hi", **extra}


def tool(name: str, ok: bool = True, attempts: int = 1) -> dict:  # type: ignore[type-arg]
    return {"type": "tool_call", "tool": name, "ok": ok, "attempts": attempts}


def write_all(log_dir: Path, traces: dict[str, dict]) -> None:  # type: ignore[type-arg]
    log_dir.mkdir()
    for name, data in traces.items():
        (log_dir / name).write_text(json.dumps(data), encoding="utf-8")


def valid_set() -> dict[str, dict]:  # type: ignore[type-arg]
    return {
        "01_rag_policy_query.json": trace(tool("search_policy")),
        "03_multi_step_tools.json": trace(tool("check_fee_status"), tool("check_timetable")),
        "04_approval.json": trace({"type": "approval_decision", "decision": "approve"}),
        "05_simulated_failure.json": trace(tool("check_timetable", ok=False)),
    }


def test_four_valid_nexus_traces_pass(tmp_path: Path) -> None:
    write_all(tmp_path / "logs", valid_set())
    ok, report = check_traces.check_logs(tmp_path / "logs", HOST)
    assert ok, report


def test_offline_or_foreign_traces_are_rejected(tmp_path: Path) -> None:
    traces = valid_set()
    traces["01_rag_policy_query.json"]["llm"] = {"provider": "offline", "model": None,
                                                 "endpoint": None}
    traces["03_multi_step_tools.json"]["llm"] = {
        **NEXUS, "endpoint": "https://api.example.com/v1/chat/completions"}
    write_all(tmp_path / "logs", traces)
    ok, report = check_traces.check_logs(tmp_path / "logs", HOST)
    assert not ok
    assert any("nexus" in p for p in report["01_rag_policy_query.json"])
    assert any(HOST in p for p in report["03_multi_step_tools.json"])


def test_missing_response_ids_and_scenarios_are_reported(tmp_path: Path) -> None:
    traces = valid_set()
    traces["04_approval.json"]["events"][0].pop("response_id")
    traces["05_simulated_failure.json"] = trace(tool("check_timetable"))
    del traces["03_multi_step_tools.json"]
    write_all(tmp_path / "logs", traces)
    ok, report = check_traces.check_logs(tmp_path / "logs", HOST)
    assert not ok
    assert report["03_multi_step_tools.json"] == ["missing (required)"]
    assert any("response_id" in p for p in report["04_approval.json"])
    assert any("SUPPORT_AGENT_FAULTS" in p for p in report["05_simulated_failure.json"])
