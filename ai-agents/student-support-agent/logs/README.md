# Execution traces

Every agent turn writes a JSON trace here. Before you submit, keep **one trace
for each of these five scenarios** and delete the rest:

| File name | Scenario |
|---|---|
| `01_rag_policy_query.json` | A policy question answered with valid citations |
| `02_voice_query.json` | A spoken question (real STT, not the sidecar) |
| `03_multi_step_tools.json` | One request that needs two or more tools |
| `04_approval.json` | An action that waits for, then gets, the student's approval |
| `05_simulated_failure.json` | A tool failure handled without crashing (`SUPPORT_AGENT_FAULTS`) |

Use a real model (`LLM_PROVIDER` other than `offline`) for these. The next
module evaluates your system from these traces, so keep them unedited.
