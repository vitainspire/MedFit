# 18. An agentic doctor chat (plan, 2 Dec 2026)

Status: **phase 1 built and working on screen, 2026-12-02** (P2). Not
committed. Built as planned, with these differences (details in
`../WORK_SUMMARY_2026-12-02.md`, section 3):

- `why_left_out` merged into `check_exercise` (7 tools, not 8).
- History: the last 6 questions **in full**, old tool results included
  (`HISTORY_TURNS`). Leaving old tool results out, or shrinking them, made
  the AI "correct" earlier answers it had looked up. The "Conversation
  memory" section below is replaced by this.
- **Step 8 done 2026-12-08:** the old one-call chat is commented out, not
  deleted (`nodes.chat()`, `_history()`, `HISTORY_FOR_CHAT`, `llm.ask()`,
  `prompts.record_block()`, `agent.main.thread_id()`), each marked "UNUSED
  since fix 18"; `README.md` and `DATA_FLOW.md` sections 6–7 describe the
  tool-using chat. 778 tests pass.
- **"New conversation" done:** built, committed, and tried on screen
  (`18a_new_conversation.md`).
- **P1–P5 question set done 2026-12-08** (`TEST_RUN_2026-12-08.md`): three failures, all fixed the same day (every rule with its reason; a CHANGED note after a cross-out; a required tool call after a change) and passed on retest.

## Why

The doctor chat is ours to design. Today it is one AI call: the code loads
the whole record, adds the conditions, the allowed exercises, the
assessment and the draft, and the AI answers from that text. It has no way
to look anything up or check anything. So:

- "Can he do Glute Bridge?" is answered by the AI reading text, not by our
  safety rules.
- Every message sends everything again (about 4,000–10,000 tokens), even
  for "what was his BP in September?".
- The AI can't say what it based an answer on.

An agent is the AI choosing its own steps: it calls tools ("get the visits
from August", "check Glute Bridge against the rules"), reads the results,
and then answers. The chat is the safe place for this: it is read-only, a
doctor reads every answer, and it decides nothing about safety.

**What does not change:** the assessment, the draft, the safety grid, the
cards and the approval stay code-driven, exactly as now. Nothing reaches a
patient until a doctor approves the plan.

## How it works

```
load_context (no AI) → agent ⇄ tools → answer
```

1. `load_context` loads the record as now, and gives the AI a short core:
   age, sex, BMI, the conditions as decided (crossed-out ones marked), whether
   a doctor must write the plan, and one line on the draft and plan (exists,
   date, source).
2. `agent`: the AI reads the question and either answers or asks for tools.
3. `tools`: the code runs them and gives the results back. Back to 2.
4. At most **5 tool calls per message**; then the AI must answer with what
   it has.

LangGraph and LangChain already support this (`bind_tools`, a tool node, a
loop back to the agent), with any provider in `LLM_MODEL`.

## Tools (phase 1: read-only)

Each tool is a plain Python function in a new `agent/tools.py`, built on
code we already have. No new rules.

| Tool | Answers | Returns | Built on |
|---|---|---|---|
| `get_visits(from_date, to_date)` or `get_visits(last_n)` | "What happened in August?", "What was he on two visits ago?" | The visits: date, doctor, complaint, diagnosis, vitals, medicines, instructions | The record already loaded (no new call) |
| `get_readings(metric)` | "How has his BP gone?" | Every reading of BP, sugar, HbA1c, Hb, SpO2, pulse, weight, height or TSH, with dates and its status (one reading, too old, missing, conflicting) | `agent/profile.py`, `store/plans.py` `latest_readings()` |
| `check_exercise(name)` | "Can he do Glute Bridge?" | The rules' verdict (safe, modify, avoid, not advised, not reviewed) per condition, the reading or age / BMI rule that leaves it out, crossed-out conditions respected | `store/plans.py` `exercise_catalog()`, `doctor_warnings()` |
| `why_left_out(name)` | "Why isn't Dead Bug in the draft?" | The rule lines that left it out | `store/plans.py` `candidates_detail()` |
| `list_programme(exercise_type)` | "Which balance exercises can she do?" | The allowed exercises of that type, position, cautions, starting dose | `store/plans.py` `candidates()` |
| `get_draft()` | "Why did the draft pick Wall Push-up?" | The waiting draft: exercises with dose and why, "Why this draft", details, ask list | `store/plans.py` `proposal_dict(full=True)` |
| `get_plan()` | "What is she doing now?" | The approved plan | `store/plans.py` `plan_dict()` |
| `get_research(condition, exercise)` | "What's the evidence for walking with BP?" | Our research lines | `data/exercise_benefits.csv` |

**Most valuable:** `check_exercise`. The rules answer, not the AI.

## Guardrails

- **One patient only.** The patient is fixed by the server for the whole
  turn; no tool takes a patient ID from the AI.
- **No write tools in phase 1.** The chat can't change a draft, cross out a
  condition, approve or reject.
- **5 tool calls per message at most.** A failing tool returns a short
  error message to the AI, never a crash.
- **Same prompt rules as now:** no medicine changes; never judge BP, sugar
  or asthma control from a reading; our exercises first, other ideas marked
  [No equipment]; plain text; under 180 words.
- **"Not in the record" stays that.** If a tool finds nothing, the AI says
  so; it never fills a gap from general knowledge.
- **Shown to the doctor:** under each answer, one small line of what was
  looked up ("Looked up: visits 2026-08-01 to 2026-09-30 · Glute Bridge
  check"). Saved with the message (`messages.meta`).

## Prompt changes (`agent/prompts.py`)

`DOCTOR_CHAT` gets a short "Tools" part: what each tool is for; check an
exercise with `check_exercise` before saying it is allowed or not; look up
visits or readings before quoting them; answer directly when the short core
already has the answer.

## Screen changes (`frontend/src/App.jsx`, `Chat`)

- The "Looked up: …" line under each answer.
- Nothing else: the doctor types as now.

## Conversation memory (gap 4, done in the same work)

Tool calls and results become part of the conversation. Kept as now in
LangGraph's checkpointer and `messages`, but:

- the AI sees the last 20 messages as now, **without old tool results**
  (only the questions and answers), so they don't pile up;
- the saved `messages` row keeps the "Looked up" list for the screen.

## Speed and cost

A message that uses tools takes 2–3 AI calls instead of 1, so a few seconds
slower. Each call is smaller (the short core, not the whole record), so the
tokens per message are about the same or fewer. On Haiku 5.5 a message
costs about $0.001 either way.

## Tests

1. **Each tool:** unit tests on the in-memory CSVs, no AI (new
   `tests/test_chat_tools.py`). E.g. `check_exercise("Glute Bridge")` for a
   P2-like patient: avoid for tinea; after crossing out tinea: allowed; for a
   P1-like patient (BMI 31.2): still left out.
2. **The loop:** a fake model that asks for tools, to test the order, the
   5-call limit, a failing tool, and the "Looked up" list.
3. **On screen:** a fixed question set on P1–P5, answers compared before
   and after:
   - "Can he do Glute Bridge?" (P1, P2, P2 with tinea crossed out)
   - "What was his BP in September?" (P1)
   - "Why was Running left out?" (P2, P3)
   - "What was she on two visits ago?" (P4)
   - "Why did the draft pick Wall Push-up?" (P5)
   - "Which balance exercises can he do?" (P3, age 66)

## Phases

| Phase | What | When |
|---|---|---|
| 1 | Read-only tools, the loop, the "Looked up" line, memory without old tool results | After this plan is agreed |
| 2 | `suggest_change`: the AI proposes a change to the draft ("Add Glute Bridge?") as a button; the change happens only when the doctor clicks, through the existing endpoints and warnings | Only if phase 1 works well |

## MCP (Model Context Protocol)

MCP is a standard way to offer tools to AI apps: a "server" exposes tools,
and any MCP "client" (Claude Desktop, Claude Code, our own agent) can use
them. **Yes, it can be integrated:** LangChain has an adapter
(`langchain-mcp-adapters`) that turns MCP tools into LangChain tools, and a
small MCP server can be written in Python (FastMCP).

**Not needed for phase 1.** Our tools live in the same backend as the agent;
plain Python functions are simpler, faster and easier to test. But writing
them as plain functions in `agent/tools.py` keeps MCP open: the same
functions can be wrapped as an MCP server later with little code.

Where it could be used:

| Use | What | Worth it? |
|---|---|---|
| A: our tools as an MCP server, for us | The same read-only tools (visits, readings, `check_exercise`, the draft) for the test patients, used from Claude Code or Claude Desktop while testing: "check P2's draft against the rules". Replaces the throwaway `ai_check.py` / `card_check.py` scripts | **Yes, good first use** (dev-side only; ask the leads first, since patient data would reach those apps) |
| B: the colleague's Patient Intelligence API as MCP | If she offers her API as an MCP server, our agent could use her tools directly | Later, if she builds it |
| C: research look-ups (e.g. a PubMed MCP server) | For us when writing `research/*.md` and cards | Yes for research work, **not in the doctor chat**: unreviewed evidence would reach the doctor |
| D: a database MCP server (SQL) | The AI writes its own queries | **No**: our rule is that the AI never writes queries (fixed SQL only) |

## Open questions

1. Is the tool list right? Anything a doctor would ask that it doesn't
   cover?
2. The "Looked up" line: always shown, or folded?
3. MCP use A: do we want it, and may patient data go to Claude Code /
   Claude Desktop for testing? (A question for the leads.)

## Files (phase 1)

- New: `agent/tools.py`, `tests/test_chat_tools.py`.
- Changed: `agent/main.py` (the loop), `agent/nodes.py` (short core,
  agent node, history without old tool results), `agent/prompts.py`
  (tools part), `agent/state.py` (tool call count), `frontend/src/App.jsx`
  (the "Looked up" line), `DATA_FLOW.md` section 6, `README.md`.
