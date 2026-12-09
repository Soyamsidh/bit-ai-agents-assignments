# Assignment 1: Intelligent Student Support Agent

Bannari Amman Institute of Technology (BIT), Sathyamangalam | Batch 1

| | |
|---|---|
| Release | Announced by your mentor |
| Submission | 3 days after release, 9:30 PM (proposed) |
| Level | Medium to hard |
| Expected effort | 2 to 3 days (about 14 to 20 focused hours for the core) |
| Focus | Prompting, RAG, voice AI, agent design, debugging |

## Your mission

It is two weeks before semester exams. A student has an incomplete lab record,
a fee question and a tight revision schedule, and the answers are scattered
across handbooks, timetables and portals.

You are joining the team that builds the **BIT Student Support Assistant**: a
text and voice agent that answers policy questions with citations, checks the
student's own records, plans next steps, and takes actions only after the
student approves.

The codebase in this folder already runs. It has an agent loop written directly
against the LLM APIs, ten tools, retrieval over campus documents, SQLite
memory, approvals, voice, JSON traces and tests. It also has **four bugs found
in a pilot** and **six features the team still needs**. Your job is to fix and
build them from the specifications in [`specs/`](specs/README.md), and to
explain every change in a live viva.

Everything runs on the **Nexus API**. Connecting the agent to Nexus is required
before any spec, and it is checked automatically: live tests call the real API,
and every submitted trace must record a Nexus model call (section 1).

The work is split into a **core** of six specs that everyone must finish, and
four **stretch** specs for extra credit. The stretch specs are independent, so
skipping them breaks nothing in the core.

| Spec | Task | Type | Level | Part |
|---|---|---|---|---|
| [SPEC-01](specs/SPEC-01-student-data-isolation.md) | A student can read another student's records | Bug | Medium | Core |
| [SPEC-02](specs/SPEC-02-chunking.md) | Chunking loses and mislabels policy text | Bug | Medium | Core |
| [SPEC-03](specs/SPEC-03-agent-loop.md) | Loop drops tool calls and crashes at the step limit | Bug | Hard | Core |
| [SPEC-04](specs/SPEC-04-approval.md) | Approval is misread and reused | Bug | Hard | Core |
| [SPEC-05](specs/SPEC-05-hybrid-retrieval.md) | Hybrid retrieval and grounded citations | Feature | Hard | Core |
| [SPEC-06](specs/SPEC-06-resilient-tools.md) | Validation, timeouts and retries for tools | Feature | Hard | Core |
| [SPEC-07](specs/SPEC-07-eligibility-workflow.md) | Deterministic exam eligibility workflow | Feature | Medium | Stretch |
| [SPEC-08](specs/SPEC-08-context-window.md) | Context window management | Feature | Hard | Stretch |
| [SPEC-09](specs/SPEC-09-voice-turn.md) | Robust voice turns | Feature | Medium | Stretch |
| [SPEC-10](specs/SPEC-10-routing.md) | Structured routing and escalation to humans | Feature | Medium | Stretch |

All data is mock data. The policy documents are written for this exercise and
are not official BIT rules.

## 1. Set up the project

You need Python 3.11 or newer and Git.

**Get the code**

```bash
git clone https://github.com/Soyamsidh/bit-ai-agents-assignments.git
cd bit-ai-agents-assignments/ai-agents/student-support-agent
```

Then create your own repository (for example, a private repository shared with
your mentor), set it as `origin` and push. Commit to it throughout the
assignment.

**Create a virtual environment and install**

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Windows (PowerShell):

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

The core project has no runtime dependencies. Optional extras:
`pip install -e ".[voice]"` for Whisper, edge-tts and pyttsx3, and
`pip install -e ".[embeddings]"` for sentence-transformers.

**Configure**

```bash
cp .env.example .env        # Windows: copy .env.example .env
```

The agent uses the **Nexus API** for real runs. Fill in `.env`:

```bash
LLM_PROVIDER=nexus
NEXUS_API_KEY=your-nexus-api-key
NEXUS_BASE_URL=https://nexusapi.navigatelabs.ai
NEXUS_MODEL=model-name-from-your-nexus-account
```

The client is `src/support_agent/llm/nexus_client.py`. It sends
`POST {NEXUS_BASE_URL}/chat/completions` with a Bearer token (no `/v1` in the
base URL). Use only the Nexus API for this assignment; do not add other
providers. To explore the code without a key, set `LLM_PROVIDER=offline`.
Never commit `.env`.

**Connect to Nexus (required)**

Check the connection, then run the live Nexus checks:

```bash
python -m support_agent ping      # prints the provider, endpoint, response id and a reply
pytest -m nexus                   # 4 live checks against the real Nexus API
```

`pytest -m nexus` makes a few real, billable requests. It checks that:

1. the endpoint is `https://nexusapi.navigatelabs.ai/chat/completions`;
2. Nexus answers a simple request and returns a response id;
3. the agent calls a record tool (`check_fee_status`) through Nexus, and its
   trace records the Nexus provider and a response id for every model call;
4. the agent calls `search_policy` through Nexus for a policy question.

These checks must pass before you submit. They fail, rather than skip, when
`NEXUS_API_KEY` or `NEXUS_MODEL` is missing. A plain `pytest` run leaves them
out, so the spec tests stay fast and free.

**Check the starting state**

```bash
pytest tests/test_existing_behavior.py     # 8 tests: all pass
pytest                                     # offline tests; most spec tests fail: that is your work
ruff check .                               # passes
```

**Try it**

```bash
python -m support_agent students
python -m support_agent chat --student BIT2023CS045
python -m support_agent search "hall ticket withheld fee dues"
python -m support_agent voice --student BIT2023CS045 samples/audio/attendance_question.wav
```

In the chat, try: *"When is my first exam?"*, *"I lost my lab record, please
raise a ticket"* and then *"No, don't book it"*. The last one shows a bug.

## 2. How the code is organised

```text
student-support-agent/
├── src/support_agent/
│   ├── agent_loop/     loop.py (the agent), router.py (SPEC-10)
│   ├── llm/            Nexus API client, offline and scripted stand-ins
│   ├── tools/          tool definitions, registry, executor (SPEC-06), fault injection
│   ├── rag/            chunker (SPEC-02), embedder, BM25 and retrievers (SPEC-05)
│   ├── memory/         session, SQLite store, context window (SPEC-08)
│   ├── guardrails/     access (SPEC-01), approval (SPEC-04), grounding (SPEC-05)
│   ├── workflows/      exam eligibility (SPEC-07)
│   ├── voice/          speech to text, text to speech, pipeline (SPEC-09)
│   ├── logs/           JSON execution traces
│   ├── app.py          wiring; cli.py: commands
│   └── messages.py     provider-neutral message types
├── prompts/            versioned prompts (system_v1, router_v1)
├── data/               mock students, timetable and policy documents
├── specs/              the ten task specifications
├── tests/              existing-behaviour tests, one test file per spec,
│                       live/ (Nexus API checks, `pytest -m nexus`)
├── docs/               architecture guide and DESIGN template
├── samples/audio/      offline voice inputs
├── logs/               your submitted traces
└── scripts/            check_traces.py (Nexus trace checker), submission packaging
```

Read [`docs/architecture.md`](docs/architecture.md) before you start.

## 3. Proposed 2 to 3-day plan

| Day | Work | Checkpoint |
|---|---|---|
| 1 | Set up, connect to Nexus (`ping`, `pytest -m nexus`), `DESIGN.md`, SPEC-01 to SPEC-04 | Nexus checks pass; all four bugs fixed |
| 2 | SPEC-05, SPEC-06, four core traces on Nexus, README notes | Core tests pass; `check_traces.py` passes |
| 3 (optional) | Stretch specs in any order (SPEC-07, SPEC-10, SPEC-09, SPEC-08), voice trace | Extra credit; submit by the deadline either way |

If you finish the core on Day 2, you may submit then. Day 3 is for stretch work
and buffer.

Run only the core tests while you work on the core:

```bash
pytest tests/test_existing_behavior.py tests/test_nexus_client.py tests/test_trace_checker.py tests/test_spec_01*.py tests/test_spec_02*.py tests/test_spec_03*.py tests/test_spec_04*.py tests/test_spec_05*.py tests/test_spec_06*.py
```

## 4. Rules

- **Specs first.** Plan each spec in `DESIGN.md` (copy
  [`docs/DESIGN_TEMPLATE.md`](docs/DESIGN_TEMPLATE.md)) before you code it.
- **Nexus only.** Use the provided Nexus client, `NEXUS_BASE_URL` and your own
  `NEXUS_API_KEY`. Do not add other model providers or point the base URL
  anywhere else. Traces from other providers fail the trace check.
- **No black-box frameworks.** Do not add LangChain, LlamaIndex, CrewAI or
  similar. Keep the loop, retrieval and state management in your own code.
- **Do not weaken the tests.** Do not edit or delete the provided tests. Add
  your own.
- **Keep the public interface.** Keep the names, error codes and statuses the
  specs and tests use.
- **Small commits.** At least one commit per spec, with the spec id in the
  message.
- **Own your code.** You may use an AI assistant to learn, but in the viva
  mentors will break a tool, change a prompt or ask an out-of-scope question,
  and you must explain the trace and fix it **without** an AI assistant.
- **No secrets.** Never commit API keys, `.env`, `memory.db` or virtual environments.

## 5. Deliverables (due 3 days after release, 9:30 PM)

1. **Your repository**, with your commit history.
2. **`DESIGN.md`**, filled in from the template.
3. **Four core traces in `logs/`**, named as in [`logs/README.md`](logs/README.md):
   a cited policy query, a multi-step query, an approval and a simulated
   failure. A voice trace is extra credit with SPEC-09. Run them on Nexus and
   check them with `python scripts/check_traces.py`.
4. **`README.md` notes:** add a short "My notes" section at the end of this
   file with the Nexus model you used, sample commands and where your agent still fails.
5. **The submission package:**

   ```bash
   python scripts/package_submission.py <your-roll-number>
   ```

   It also runs `pytest -m nexus` and the trace checker, and records both
   results in the manifest. Upload `submission/submitted.zip` and
   `submission/submission-manifest.json`.

## 6. Definition of done

- The core tests pass: the existing-behaviour tests, the Nexus client tests
  and the tests for SPEC-01 to SPEC-06 (command in section 3).
- The tests pass for every stretch spec you claim. Unclaimed stretch tests may
  still fail.
- `ruff check .` passes.
- Each completed spec's acceptance criteria are met, including the `DESIGN.md` notes.
- `pytest -m nexus` passes with your own Nexus key and model.
- `python scripts/check_traces.py` passes: the four core traces come from real
  runs on the Nexus API, with the Nexus endpoint and a response id for every model call.
- You can explain and debug any part of the flow live.

Formal LLM evaluations are not part of this assignment. Keep your traces clean:
the next module evaluates this system from them.
