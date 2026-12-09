# Execution traces

Every agent turn writes a JSON trace here. Before you submit, keep **one trace
for each of these scenarios** and delete the rest. The four core traces are
required; the voice trace is extra credit with SPEC-09.

| File name | Scenario | Part |
|---|---|---|
| `01_rag_policy_query.json` | A policy question answered with valid citations | Core |
| `02_voice_query.json` | A spoken question (real STT, not the sidecar) | Stretch |
| `03_multi_step_tools.json` | One request that needs two or more tools | Core |
| `04_approval.json` | An action that waits for, then gets, the student's approval | Core |
| `05_simulated_failure.json` | A tool failure handled without crashing (`SUPPORT_AGENT_FAULTS`) | Core |

Run these on the Nexus API (`LLM_PROVIDER=nexus`). Each trace records which
model client ran the turn, and each model call records the id Nexus returned:

```json
"llm": {"provider": "nexus", "model": "<your model>",
        "endpoint": "https://nexusapi.navigatelabs.ai/chat/completions"},
"events": [{"type": "llm_call", "response_id": "<id from Nexus>", ...}, ...]
```

Check your traces before you submit:

```bash
python scripts/check_traces.py
```

It fails a trace that was not run on Nexus (offline or another provider, or a
different endpoint), has a model call without a response id, or does not show
its scenario: `search_policy` for 01, two or more different tools for 03, an
approved `approval_decision` for 04 (save the turn where you said yes), and a
failed or retried tool call for 05.

The next module evaluates your system from these traces, so keep them unedited.
