# 07. Don't flag "provisional diagnosis"

Manager's ID: A2 · Size: tiny · Status: **built 2026-11-20**

## Problem

In this clinic every diagnosis is written in the "provisional" field; the
"confirmed" field is empty in all five records. The AI treats that as a
gap.

## Seen in

- **P3:** concern "Asthma diagnosis … is recorded as provisional".
- **P5:** missing "confirmed diagnosis (current diagnosis is provisional)".

## Change

1. `agent/prompts.py` (`ASSESS`): "In this clinic the diagnosis is written
   in the provisional field. Don't mention that a diagnosis is provisional,
   and don't list a confirmed diagnosis as missing."
2. Optional, in code: drop a concern or missing item that only says
   "provisional" (the AI doesn't always follow the prompt).

## Done when

No "provisional" concern or missing item for P3 and P5.

## Built (2026-11-20)

- `agent/prompts.py` (ASSESS): "doctors write the diagnosis in
  diagnosis_provisional… never say a diagnosis is provisional or
  unconfirmed, and never list a confirmed diagnosis as missing."
- `agent/assess.py`: `about_provisional()` drops a concern or missing item
  that only says a diagnosis is provisional / unconfirmed ("recorded as
  provisional", "confirmed diagnosis", "not yet confirmed"). A concern that
  just mentions a provisional diagnosis (e.g. "chest pain with a
  provisional diagnosis of gastritis") stays.
- Tests in `tests/test_chat.py` (7 new); 440 pass.
- Checked on the 5 saved assessments (read-only, 35 items): it drops
  exactly P3's "recorded as provisional" concern and P5's "confirmed
  diagnosis" missing item; nothing else.
