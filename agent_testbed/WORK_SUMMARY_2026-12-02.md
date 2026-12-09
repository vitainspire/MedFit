# Work summary, 2 December 2026

## In short

- **Fix 17 F checked on screen (P2, P1): passed.** Two frontend regexes had
  lost their backslashes (button labels missing every "s", no "⚠ Recorded"
  warning); fixed. Committed by the user today (`1b2f238`).
- **Doctor chat, gaps 1 and 2 fixed:** the chat follows crossed-out
  conditions, and sees the whole waiting draft. Committed (`16f1738`).
- **The doctor chat is now an agent (fix 18, phase 1): built and working on
  screen.** It looks things up with 7 read-only tools (visits, readings, an
  exercise check against our rules, the allowed exercises, the draft, the
  plan, our research), then answers. Each answer shows "Looked up: …".
  Plan: `fixes/18_agentic_chat.md`.
- **A real problem found and fixed on the first try:** the AI "corrected"
  earlier answers it had in fact looked up. Two fixes failed; the third
  (earlier turns sent in full) works.
- **720 automatic tests pass** (674 on 1 Dec). Fix 18 is **not committed**.
- **Tomorrow:** the "New conversation" button
  (`fixes/18a_new_conversation.md`, the user builds it).

As always, the chat is for doctors only and changes nothing: it can't edit a
draft, cross out a condition or approve a plan.

## 1. Fix 17 F on screen

Tested by the user with the plan from 1 Dec (section 6, item 1).

| Patient | What we checked | Result |
|---|---|---|
| P2 `069d26fe-5bd8-4020-8fbe-5d473d44ce83` | Buttons; cross out Tinea → the 4 floor exercises allowed; "Generate again" → the crossed-out line in "Why this draft", Tinea's why parts gone; uncross | **Passed** |
| P1 `6959e408-f855-4f21-82b7-87a346012529` | Cross out Tinea → floor exercises stay out (BMI 31.2) | **Passed** |

**Bug found and fixed** (`frontend/src/AgentPanel.jsx` lines 131, 137): two
regexes had lost their backslashes. `/s*(.*?)/g` removed every "s" from the
button labels ("Athma", "viit", "Fungal kin") and never removed the
bracket part; `/d{4}-d{2}-d{2}/g` never matched a date, so "⚠ Recorded … days
ago" never showed. Now `/\s*\(.*?\)/g` and `/\d{4}-\d{2}-\d{2}/g`; both
checked on screen. Same damage in `README.md` (a hidden backspace in `cd
agent_testbed\backend`, lines 103 and 112): fixed.

**Not done today (still open from 1 Dec):** the full P1–P5 retest of fix 17
and the severity change (`fixes/TEST_RUN_2026-12-02.md`), telling the leads
about the severity change, and the open items 4–7 from
`fixes/TEST_RUN_2026-11-30.md`.

## 2. Doctor chat: gaps 1 and 2 (committed `16f1738`)

Found when reading the chat code:

| Gap | Problem | Fix |
|---|---|---|
| 1 | The chat ignored crossed-out conditions: on P2 with Tinea crossed out, it still said the floor exercises were left out | `programme()` reads `crossed_conditions`; a crossed-out condition is marked `[CROSSED OUT by Dr X on …]` and not used to choose exercises (`agent/nodes.py`) |
| 2 | The chat saw only that a draft existed, not what was in it | `load_context` loads the whole draft (`proposal_dict(full=True)`) |
| 3 | Every message sends the whole record again | **Parked:** about $0.001 a message on Haiku; not worth it now (prompt caching was the plan) |
| 4 | LangGraph's copy of each chat grows forever | Became part of fix 18 (section 3) |

## 3. Fix 18: the agentic doctor chat (phase 1)

The leads left the chat to our own design. Agreed today: make it an agent
with read-only tools; the assessment, the draft and the approval stay
code-driven. Plan with guardrails and where MCP fits:
`fixes/18_agentic_chat.md`. Built step by step (the user wrote steps 1–5a
from snippets; I prototyped each step in the scratchpad first, then made
5b piece 2, step 6, step 7 and the history fixes).

### How it works now

```
load_context (no AI) → agent ⇄ tools → answer
```

1. `load_context` loads the record and works out what the rules decided
   (`facts`: conditions, crossed-out ones, readings, age, BMI, whether a
   doctor must write the plan).
2. The AI gets a **short core**: the instructions, CONDITIONS (as decided),
   STATUS (one line each on the draft, the plan, an open concern) and PATIENT
   (age, sex, BMI, recorded conditions, vital flags, current medicines,
   alerts, other history, follow-up counts, clinic summary, labs). No visits,
   draft or exercise list: those come from the tools.
3. It asks for tools, gets the results, and answers. **At most 5 tool calls
   per question**, then it must answer (`tool_choice` "none").

### The 7 tools (`agent/tools.py`, new)

| Tool | Answers | Built on |
|---|---|---|
| `get_visits` | What happened at a visit or over a period | The record already loaded |
| `get_readings` | Every reading of BP, sugar, HbA1c, Hb, SpO2, pulse, TSH, weight or height, with its status | `agent/profile.py` |
| `check_exercise` | "Can he do X?" and "why isn't X in the draft?": the rules answer, with the rule line that left it out | `store/plans.py` `candidates_detail()`, `exercise_catalog()` |
| `list_programme` | "Which exercises can she do?" (by type) | `candidates_detail()` |
| `get_draft` | The waiting draft as the doctor sees it | `proposal_dict(full=True)` |
| `get_plan` | The approved plan | `plan_dict()` |
| `get_research` | Our research lines per condition | `data/exercise_benefits.csv` |

- **The patient is fixed by the server:** each tool gets the record from the
  graph state (`InjectedState`); the AI never sees or passes a patient ID
  (checked by a test on every tool's schema).
- **Read-only:** no tool writes anything.
- **A failing tool** returns a short error to the AI, never a crash.
- **Change from the plan:** `why_left_out` was merged into `check_exercise`
  (the same answer for both questions; one tool is easier for the AI).

### "Looked up" under each answer

Our code turns the AI's real tool calls into plain words ("Glute Bridge
check", "Pulse readings", "visits 2026-09-01 to 2026-09-30", "the draft"),
saved with the answer (`messages.meta.looked_up`), returned by `/chat`, and
shown in small grey text under the answer, also after a reload. It is built
from the tool calls, not the AI's text, so the AI can't fake it.

### The problem found on screen, and the fix

On P2's first try, every fact was right, but from the second question on the
AI added paragraphs like "I should correct my earlier answers: I gave them
before looking anything up". The saved look-ups proved every answer had been
looked up.

| Try | What earlier turns looked like to the AI | Result |
|---|---|---|
| 1 | Question and answer only, tool calls left out (to keep history small) | It took its answers for answers from memory, re-checked them (wasted tool calls) and "corrected" them |
| 2 | Answer + a line "(Looked up for this answer: …)" | No more re-checking, but it **copied the line** into its own answers |
| 3 | Tool calls kept, old results replaced by a short stub | It read the stub as "only a placeholder" and called fresh answers "not verified" |
| 4 (kept) | **Earlier turns exactly as they happened**, the last 6 questions (`HISTORY_TURNS`) | **Clean**: no corrections, no repeat look-ups |

Lesson: when the AI sees an answer that its visible evidence doesn't
support, it flags it. Any shrinking of old results causes that; the full
history costs a little more and is right.

P2's chat (with doctor `4d9b2f36…`) was full of the bad paragraphs, which
the model kept copying, so it was **deleted with the user's OK**: one
transaction on its exact thread ID, 140 + 74 + 56 checkpoint rows and 18
messages; nothing else touched. Tomorrow's "New conversation" button
replaces this kind of delete.

### Checked on screen (P2, after the fix)

| Question | Looked up | Checked against the data |
|---|---|---|
| Can he do Glute Bridge? | Glute Bridge check | Right: tinea, with the 3 other floor exercises |
| What was his pulse in September? | Pulse readings | Right: 98 (2026-09-08), 90 (2026-09-21); "86 to 101" right too |
| Why was Running left out of the draft? | Running check, the draft | Right: no SpO2 in 30 days; the quote is word for word from the draft |
| Which balance exercises can he do? | allowed balance exercises | Right: Standing on One Leg, Heel-to-Toe Walk, with doses; "in the draft or not" right, from the draft it had fetched two turns before |

## 4. Decisions taken today

- The chat becomes an agent with read-only tools; no write tools in phase 1.
- `why_left_out` merged into `check_exercise`.
- Prompt caching (gap 3) parked: about $0.001 a message.
- MCP: not needed for phase 1; the tools are plain functions, so an MCP
  server for our own testing can wrap them later (the leads must agree,
  since patient data would reach those apps). Never a SQL MCP server.
- History: the last 6 questions in full (section 3).
- "Looked up" always shown, not folded.
- "New conversation" instead of deleting chats; old ones kept for review.

## 5. All changes today

| File | Change | Committed |
|---|---|---|
| `frontend/src/AgentPanel.jsx` | The two regexes (section 1) | Yes |
| `README.md` | The two `cd agent_testbed\backend` lines | No |
| `backend/agent/nodes.py` | Gaps 1, 2 (committed); then `facts` from `programme()`, `tool_calls` reset, `_system()` (short core), `_turn_messages()` (full last 6 turns), the `agent` node, `after_agent()`, `_label()`, `looked_up()`; imports tidied | Part |
| `backend/agent/tools.py` | **New**: the 7 tools, their LangChain wrappers (`TOOLS`) | No |
| `backend/agent/llm.py` | `ask_with_tools()` (tools bound; `answer_now` → no more tool calls) | No |
| `backend/agent/main.py` | The graph: `load_context → agent ⇄ tools`; `build_graph(checkpointer=…)`; `run_turn` saves and returns `looked_up` | No |
| `backend/agent/state.py` | `facts`, `tool_calls` | No |
| `backend/agent/prompts.py` | Gap prompt lines (committed); then the new `DOCTOR_CHAT` (a "Tools" part; the clinical rules word for word), `core_block()`, `status_block()` | Part |
| `frontend/src/App.jsx`, `styles.css` | The "Looked up" line | No |
| `backend/tests/test_chat.py` | Gap tests (committed); `[:3]` on the old ones, 2 `facts` tests | Part |
| `backend/tests/test_chat_tools.py` | **New**: 40 tests (tools, wrappers, agent node, loop, history, prompt) | No |
| `fixes/18_agentic_chat.md`, `fixes/18a_new_conversation.md` | **New**: the plans | No |
| `fixes/README.md` | Rows 18 and 18a | No |

**Database (temp DB):** no schema change today. Rows: P2's chat deleted
(section 3). Read-only queries to check answers.

**Still in the code, unused (to remove in step 8):** `nodes.chat()`,
`_history()`, `HISTORY_FOR_CHAT`, `record_block()`, and the EXERCISES text
`programme()` still builds (`chat_exercises`).

## 6. Next steps (3 Dec)

1. **Build "New conversation"** (`fixes/18a_new_conversation.md`, 7 steps,
   the user). Check on screen; I can run the read-only check.
2. **Step 8 of fix 18:** remove the unused code above (and the old tests of
   the EXERCISES text); update `DATA_FLOW.md` section 6 (the chat) and
   `README.md` (graph, tools); mark fix 18 phase 1 built.
3. **The P1–P5 question set** from `fixes/18_agentic_chat.md` ("Tests", item
   3), written up as `fixes/TEST_RUN_2026-12-03_chat.md`.
4. **Commit** fix 18 once 1–3 pass.
5. **Still open from 1 Dec:** the full P1–P5 retest of fix 17, telling the
   leads about the severity change, decision on E's colour label, items 4–7
   of `TEST_RUN_2026-11-30.md`.
