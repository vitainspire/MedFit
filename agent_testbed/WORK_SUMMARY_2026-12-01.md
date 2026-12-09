# Work summary, 1 December 2026

## In short

- **Fix 17 (a shorter, readable draft) is built:** parts A, B, C, D and F,
  and E in part. Details in `fixes/17_readable_draft.md`.
  - A: "Ask before approving" is shorter: the rules pick the questions,
    the AI merges and words them, code checks the result.
  - B: "Why this draft" says which conditions the draft is for, a point
    per condition, the concerns (which don't change the exercises) and
    the dose; the full rule lines are folded under "Details".
  - C: each exercise's "Why" is a few words per condition ("BP: lowers
    resting BP about 4-5 mmHg · Weight: burns energy").
  - D: the dose is one plain row ("10 min a day · 5 days a week · up to
    45 min").
  - E: "How hard" removed from the doctor's card (the patient still sees
    it). The colour label is not built.
  - F: condition buttons: the doctor can cross out a condition that is no
    longer active; its exercises come back into the list.
- **Severity: the "middle way".** An AI "severe" stops the draft only
  when its reason is quoted from a visit's diagnosis; from a complaint it
  is a warning on top of the draft. 20 serious-illness wordings added as
  aliases (cirrhosis, cancer, dialysis…) so the rules catch them first.
- **One new table and two new columns** in the temp DB (created by hand in
  Supabase today).
- **674 automatic tests pass** (591 on 30 Nov). Nothing is committed yet.
- **Not yet tested on screen:** the backend must be restarted first.
  Testing is planned for 2 Dec (section 6).

As always, **nothing reaches a patient until a doctor approves the plan**.

## 1. Fix 17: what was built

| Part | What the doctor sees now | Main code |
|---|---|---|
| A | About 8–10 questions instead of 14. Must-keep questions first in their own wording (chest pain, pregnancy, sugar tablets, reliever, back red flags, a card's missing reading, repeat BP). Overlaps merged, "From the record" items shortened by the AI. The height question written by code, only when a BMI rule depends on it. The weight slip asked too. The hands question only with Wall Push-up. No smoking question, no provisional line | `agent/draft.py` `ask_items()`, `tidy_asks()`, `rules_asks()`; `ask_before_approving.csv` and `condition_cards.csv` columns `keep`, `only_if`; `agent/routing.py` `height_question()` |
| B | "Why this draft" as bullet points: provisional line, "This draft is for: …", one point per condition (what it does, what it left out, by name), "Also noted: …" (at most 4 concerns, "These don't change the exercises"), "Dose: …", the screening note. "Details" folded below | `agent/draft.py` `why_this_draft()`; `store/plans.py` `candidates_detail()`; new column `plan_proposals.reason_details`; `Bullets` in `AgentPanel.jsx` |
| C | Each exercise: "BP: … · Weight: … · Tinea: …", a few words each. Code checks each part (a real condition, numbers only from that condition's research line or age/BMI, no cure/prevent/treat). No more "chosen by the safety rules" | `agent/draft.py` `why_parts()`, `_why()`; `store/plans.py` `WHY_LABELS`, `benefit_by_code` |
| D | "[10] min a day · [5] days a week · up to 45 min"; "[2] rounds of [5]"; "[2] × hold [10] sec, each side" | `DoseRow` in `AgentPanel.jsx` |
| E | No "How hard" on the doctor's card | `AgentPanel.jsx` |
| F | "Conditions for choosing exercises" above "+ Add an exercise", with Cross out / Uncross. "+ Add an exercise" lists allowed exercises first, the rest folded under "Other exercises (a warning if added)". Also removed: the weekly walking line under the exercises (the "Dose" line says it) | `store/crossed.py` (new); `store/plans.py` `condition_buttons()`, `card_codes`; `app/main.py` 2 new endpoints; `ConditionButtons` in `AgentPanel.jsx` |

**F in short** (agreed procedure):
1. Cross out = the condition is no longer active for this patient. It is
   saved for the patient (not one draft).
2. The exercise list and warnings update at once; nothing in the current
   draft is removed.
3. "Generate again" chooses the exercises without it; "Why this draft"
   shows one line ("crossed out by Dr X on …; not used to choose
   exercises"); the ask list, advice and assessment still have it.
4. Uncross by hand at any time, or automatically when a visit after the
   latest cross-out date records the condition again. Cured again: cross
   out again.
5. Can't be crossed out: "doctor must write" conditions, readings and
   missing-reading cards.
6. "Generate again" replaces the waiting draft, so hand edits are lost
   (as before; the user chose to keep it so).

## 2. Severity and serious illnesses

| | Before (fix 15) | Now |
|---|---|---|
| AI "severe", quote from a visit's **diagnosis** | Stop | **Stop** ("AI rated it severe from a diagnosis: …") |
| AI "severe", quote from a **complaint** or no reason | Stop (with a quote) | **Warning** on top of the draft, in bold: "AI suggests a doctor writes this plan: …" |

- Why: P1 (6959e408) was moderate 3 times and severe once on the same
  record, on the complaint word "weakness" (20 Jul). The AI's real catches
  (pancytopenia, cirrhosis, October dry run) were diagnoses.
- "From a diagnosis" is checked in the diagnosis texts themselves, not
  taken from the AI's own "where".
- New aliases → `other_unlisted` (a doctor writes the plan): cirrhosis,
  liver disease, chronic liver disease, jaundice, hepatitis, pancytopenia,
  carcinoma, cancer, malignancy, malignant, tumour, tumor, metastasis,
  metastatic, dialysis, renal failure, kidney failure, ESRD, tuberculosis,
  Koch's. Short forms (TB, Ca, CLD) left out on purpose.
- Rules-only check of P1–P5: unchanged (P4 still severe from "Vertigo").
- **To tell the leads:** fix 15's AI-severe rule was still waiting for
  their yes; this replaces it (noted in `fixes/15_decisions.md` item 4).

## 3. Decisions taken today

- Medicine questions from the AI in "Ask before approving" are fine.
- Smoking question cut; leg pain asked of everyone; the floor question
  stays (it lets the doctor add floor exercises back, manager's R1/R2).
- A doctor's hand edit keeps the draft-time ask list.
- The exercise "Why" is for the doctor only; a patient line is for later.
- "up to 45 min" kept as the wording of the rules' limit.
- F: crossed out = no longer active; saved per patient; auto-uncross when
  recorded again; "Generate again" may drop hand edits (kept as before).

## 4. Database changes (temp DB, schema `agent_tmp`)

Run by hand in Supabase on 1 Dec (the SQL is in this session's notes and in
`store/models.py` / `store/seed.py`, which also create them on start):

| Change | What for |
|---|---|
| New table `crossed_conditions` (id, patient_id, code, action, by_doctor, note, created_at; index on patient_id, code, created_at; RLS on) | F: one row per cross / uncross |
| `plan_proposals.crossed_out` (JSON) | F: what was crossed out when the draft was made |
| `plans.crossed_out` (JSON) | F: what was crossed out when the plan was approved |
| `plan_proposals.reason_details` (TEXT) | B: the "Details" lines (added by the backend on start) |

The reference tables (`ask_before_approving`, `condition_cards`) get their
new `keep` / `only_if` columns when the backend restarts (they are rebuilt
on every start).

## 5. Tests and checks

- `tests/`: 674 pass. New files: `test_ask_list.py`,
  `test_why_this_draft.py`, `test_exercise_why.py`, `test_crossed.py`;
  more in `test_rules.py`, `test_decisions_15.py`,
  `test_joint_hand_skin.py`, `test_low_bp_underweight.py`; older tests
  updated to the new wording.
- Read-only checks with the AI (every session on an in-memory copy of our
  CSVs; nothing written): P1, P2, P5 for A, B, C. Script:
  `ai_check.py` in the session scratchpad (rebuild from the description
  in `fixes/16_CARDS_STATUS.md` if gone).
- Seen on screen today (before the last changes): P1 and P2 for A and B
  (ask list, "Why this draft", Details, bullets, dose row).

## 6. Next steps (2 Dec)

**First:** restart the backend (new endpoints, new reference columns).

1. **F on screen**, P2 (`069d26fe-5bd8-4020-8fbe-5d473d44ce83`): the
   buttons; cross out Tinea → the 4 floor exercises in the allowed list,
   "⚠ Recorded … days ago", Tinea struck through in the assessment;
   "Generate again" → the crossed-out line in "Why this draft"; uncross.
   Then P1 (`6959e408-f855-4f21-82b7-87a346012529`): cross out Tinea →
   floor exercises stay out (BMI 31.2). Crossing out adds rows to
   `crossed_conditions` (expected).
2. **Full retest of P1–P5** ("Generate again" each) for all of fix 17,
   the severity change and the 30 Nov items 1–3 (doses wording,
   provisional wording, refer reason on P4). Write it up as
   `fixes/TEST_RUN_2026-12-02.md` like the earlier runs.
3. **Watch:**
   - P2 fell back to a rules draft once in 4 read-only runs (reason not
     caught; on screen it is the first line of "Why this draft").
   - The AI sometimes writes filler why parts ("Tinea: done standing").
   - P1's ask list can reach 11 (our questions are never cut).
   - Prompt-only rules (no code check): "Also noted" leaving out concerns
     that restate a condition; why parts only for conditions it helps.
4. **Still open from `TEST_RUN_2026-11-30.md`:** 4 the vertigo rule
   (decision), 5 BMI question when BMI is unknown (P5), 6 feet question
   for tinea on the feet (P2), 7 P1's pulse 105 vs 97 (check). Item 8
   (Wall Push-up BP line) is fixed by C; item 9 (duplicate lines) mostly
   by A and B.
5. **To decide:** E's colour label (Easy / Moderate / Hard), or drop it.
6. **Tell the leads** about the severity change (section 2).
7. **Commit** once the retest passes (nothing committed yet).

## Files changed today

- Backend: `agent/draft.py`, `agent/prompts.py`, `agent/routing.py`,
  `agent/assess.py`, `store/plans.py`, `store/models.py`, `store/seed.py`,
  `store/crossed.py` (new), `app/main.py`.
- Data: `data/ask_before_approving.csv`, `data/condition_cards.csv`,
  `data/condition_aliases.csv`.
- Frontend: `src/AgentPanel.jsx`, `src/styles.css`.
- Tests: see section 5; `tests/conftest.py`.
- Docs: `fixes/17_readable_draft.md`, `fixes/README.md`,
  `fixes/15_decisions.md`, `DATA_FLOW.md`, `README.md`, this file.
