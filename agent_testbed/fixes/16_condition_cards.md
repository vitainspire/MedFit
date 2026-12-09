# 16. Condition cards: required readings, and what to do when one is missing

Source: the manager's feedback (20 Nov 2026) on the missing-vitals report ·
Status: **step 0 (16a) and the diabetes card built as a POC 2026-11-21**; the other cards to do (list at the end)

## The manager's point

> The question isn't whether a vital is missing. Is the missing vital
> important for the exercise for this patient's condition? Heart rate
> missing for a diabetic whose sugar is recorded doesn't matter. The
> pipeline should know what is important and why, and if a required vital
> is missing, decide the next step.

## Why a new approach (not more per-patient fixes)

For a month every reviewed patient has shown a new gap, and each was fixed
for that patient. That doesn't end. Instead:

1. **One "condition card" per condition**, written once from guidelines,
   stored as data the pipeline reads (CSV → temp DB, like the grid):
   - required readings and how recent (window);
   - if one is missing: other evidence to look for → a safe default → the
     test to order;
   - red flags that send the patient to a doctor;
   - exercise limits by value; patient advice; questions for the doctor.
   Most parts already exist as data (`safety_grid.csv`, `reading_rules.csv`,
   `conditions.csv` `patient_advice`, `ask_before_approving.csv`,
   `time_windows.csv`). Missing: **required readings** and **what to do
   when one is missing**.
2. **Fixed scope:** BP (372 clinic patients), diabetes (174), thyroid (48),
   asthma (28), obesity, joints, skin. Anything else → a doctor writes the plan.
3. **Fixed test set:** about 30–50 real patients across those conditions,
   expected results agreed once with a doctor; every change is run against
   the whole set with the in-memory Claude harness (`TEST_RUN_2026-11-20.md`).
   Feedback becomes a change to a card, checked on all patients.
4. **Backbone:** ACSM pre-exercise screening (current activity, known
   disease, signs or symptoms → whether clearance is needed); each card sits
   under it.
5. **Limits:** decision support; safe by default; says what is missing,
   why and what to do; the doctor approves every plan.

## Evidence (checked 2026-11-20)

- **The real gap is sugar.** A BP patient with no recent BP reading is
  treated as 140/90 (`store/plans.py` `ASSUMED_BP`, `reading_limits`): no
  holding or vigorous exercises. A diabetes patient with no recent sugar
  reading gets **no sugar limit at all**: the sugar rows of
  `data/reading_rules.csv` (≥250 no vigorous; ≥300 or <70 no plan) only
  apply when a reading exists. Only the label changes ("Diabetes, control
  not known").
- In the 33 test patients, 13 have diabetes; **12 have no recent sugar**
  (10 none at all; 016e4c77 only an old lab report; bd8b445c one reading
  in 20 visits, May); only 26fde3bc has one (24 Sep).
  `testing/MISSING_VITALS_REPORT.md`.
- Hb is never recorded as a vital (no Hb label in any `/summary`);
  011f5bcd (diabetes + BP) has no BP reading at all.

## First card: diabetes (the template)

1. Other evidence first: a sugar or HbA1c in a lab report (sugar already
   used; HbA1c read since fix 16a, not yet used by a rule);
   "uncontrolled" in the doctor's words (already → doctor); **signs of high
   sugar in complaints** (excessive thirst, passing urine often, unexplained
   weight loss, blurred vision → doctor) and **complications** in
   diagnoses (neuropathy → foot care, feet checked; retinopathy → no
   straining or head-down). New.
2. Nothing alarming → **safe default**, as for BP: treat sugar as possibly
   high: moderate effort only, no vigorous (the 250 band).
3. Patient advice when sugar is unknown: "If you have a sugar meter, check
   before exercise: below 100 eat something first; above 250 don't exercise
   that day."
4. Doctor's next step at the top of "Ask before approving": "Order a
   fasting sugar or HbA1c"; draft provisional; "Generate again" when the
   reading arrives applies the normal sugar rules.

Then the same pattern for BP (add "check BP before approving") and thyroid
(resting pulse).

## Needs

- The manager's agreement on this approach.
- A doctor to sign off the cards and the test set's expected results.

## Built: the diabetes card (POC, 2026-11-21)

Built ahead of the manager's agreement, as a POC to show. Values from
`research/DIABETES.md`, not clinically reviewed.

- **`data/condition_cards.csv`** (new): one row per card. Columns:
  `condition` (codes), `needs` (the reading), `counts_also` (readings that
  count instead), `if_missing` (what to leave out while it is missing, e.g.
  `intensity=vigorous`), `missing_note` (what the doctor sees), `ask`,
  `advice`, `stop_signs`, `stop_reason`, `note`. Loaded at startup into the
  table `condition_cards` (`store/models.py` `ConditionCard`,
  `store/seed.py` `condition_cards()`; a card with an unknown condition or
  reading is dropped with a warning).
- **`store/cards.py`** (new): reads the cards; `missing()` = the cards of
  the patient's conditions whose readings are all missing. **No number is
  ever assumed** for a missing reading (decided 2026-11-21): it stays "not
  known", and the card says what to leave out until a reading arrives.
- **The diabetes card** (`diabetes_controlled`; `diabetes` is refer, so a
  doctor writes it anyway). While there is no sugar **and** no HbA1c
  reading in 90 days:
  1. sugar is **not known**, and vigorous exercise (Running) is left out
     (`store/plans.py` `reading_limits()`), shown as "Sugar not known (no
     sugar or HbA1c reading in the last 90 days): vigorous exercise left out
     until a reading is available. Left out: Running." (First built as
     "sugar treated as 250"; changed the same day: no assumed number);
  2. **"No sugar or HbA1c reading in the last 90 days: order a fasting sugar
     or HbA1c, then Generate again."** is the first item of "Ask before
     approving" (after the provisional line) (`agent/draft.py` `ask_first()`);
  3. the patient gets **"If you have a sugar meter, check it before you
     exercise: below 100, eat something first; 250 or above, don't exercise
     that day."** (`patient_instructions()`);
  4. **thirst or passing urine often** in a complaint of the last 6 months
     sends the patient to a doctor (`agent/routing.py` `_card_stops()`).
- **HbA1c band** (`data/reading_rules.csv`): HbA1c 10% or above → no
  vigorous exercise (the research doc's open question, POC value).
- Fixed on the way: `repeat_bp()` (fix 15) now looks at BP's own limits only
  (the card's assumed sugar made a normal BP ask for a repeat).
- Tests: `tests/test_cards.py` (13 new); one older diabetes test given a
  sugar reading (with none, Running is now left out, as designed). 516 pass.

**Checked on real records** (read-only: API read, rules only, everything
saved went to an in-memory copy of our CSVs):

| Patient | Sugar / HbA1c | Result |
|---|---|---|
| P4 03cf014c | none | Order line first, meter line; Running already out by BP |
| P5 1123000d | none | Running left out ("Sugar not known…"), order line, meter line |
| 26fde3bc | sugar 130 (24 Sep) | No card action (severe for other reasons) |
| 016e4c77 | none recent (HbA1c 7.6% too old) | Severe (tingling); the order line is in the ask list |
| P1 6959e408 | no diabetes | No card action |

## Checked on screen and with the AI (2026-11-21)

- **On screen** (after a restart; pasted by us): P5 1123000d "Sugar not
  known… Left out: Running", order line first, meter line, no assumed
  number; P4 03cf014c the same plus repeat BP; 26fde3bc (sugar 130) no card
  lines; P1 6959e408 the 16a pulse and weight concerns, pulse in the ask
  list. Also seen live: fix 15's checked "AI rated it severe: … ("numbness
  in both hands and feet", visit 2026-08-06, complaint)" (26fde3bc).
- **Found and fixed:** the AI quoted our readings summary as evidence
  (Obesity: `readings, BMI: "BMI: 31.2"`, P1 and P4). `agent/assess.py`
  `_quotable()`: AI quotes are checked against the record without
  `readings`. 1 test; 517 pass.
- **With the real AI, in memory** (Claude Haiku; records from the API; every
  database session pointed at an in-memory copy of our CSVs, nothing
  written): P2 069d26fe AI draft, pulse concern and ask item, no card lines;
  016e4c77 severe (tingling), HbA1c 7.6% from the lab report seen as too
  old, order line in the ask list; P4 03cf014c AI draft, card lines, Obesity
  evidence now only "BMI measured 2026-10-06" (quote fix confirmed).
- Seen, not from this fix: the AI repeats the rules' pulse concern in its
  own words (P2: "Pulse 98 to 101/min…"), like the leg pain before (open
  item 6, repeated lines); 016e4c77 the AI mapped "tingling sensation on
  hand" to hand pain (tingling is a nerve sign; she is severe for it anyway).

## Built: the BP card (POC, 2026-11-21)

- Row in `data/condition_cards.csv` for `bp_controlled|high_bp|bp_any`:
  no BP reading in 90 days → "BP not known (no BP reading in the last 90
  days): holding and vigorous exercises left out until a reading is
  available."; ask "No BP reading in the last 90 days: check BP before
  approving, then Generate again."; advice "If you have a BP machine…
  180/110 or above, don't exercise…" (research/HYPERTENSION.md).
- The assumed 140/90 is gone (`store/plans.py`: `ASSUMED_BP` removed;
  `BP_TARGET` = the 140/90 threshold, used only to judge real readings).
  Same plans as before, no number.
- Card format: `if_missing` takes several leave-outs separated by ";";
  the rules' markers (`bp_any`…) are allowed as codes.
- Repeat BP (fix 15) stays a reading rule: it also applies to a patient
  with no BP diagnosis (P4's one reading 131/90).
- Tests: 6 new in `tests/test_cards.py`, 3 updated; 523 pass.
- Checked: with the AI in memory (011f5bcd, 016e4c77: the BP check line;
  P1 with readings: unchanged) and on screen (011f5bcd: both order lines,
  "BP, control not known", no 140/90 anywhere).

## Built: the thyroid card (POC, 2026-11-21)

- Row in `data/condition_cards.csv` for `hypothyroid` (a bare "thyroid" is
  treated as underactive unless the pulse is 90+, so it gets the card too):
  needs a resting **pulse** (30 days), a **TSH** (90 days) counts instead.
  Missing → "Resting pulse not known (…): vigorous exercise left out until a
  reading is available"; ask "check the resting pulse before approving
  (90/min or above: possibly overactive, a doctor decides)"; advice: count
  the pulse, 90+ at rest → no exercise that day; stop signs (tremor, shaking
  hands, weight loss, heat intolerance, excessive sweating, racing heart)
  with no reading → doctor. Source: research/THYROID.md (ATA 90/min).
- **TSH** is now read from lab reports (`app/clinic_api.py`: TSH, S. TSH,
  serum TSH, thyroid stimulating hormone; units mIU/L or uIU/mL, the same
  number; mIU/mL is not read), a reading like HbA1c (`store/plans.py`,
  `store/seed.py`, `agent/profile.py`, `data/time_windows.csv` row `tsh`,
  the doctor screen). `data/reading_rules.csv`: TSH 10 or above → no
  vigorous (POC; doctor question 2 in research/THYROID.md).
- Tests: 7 new in `tests/test_cards.py`, 2 updated; 530 pass.
- Checked read-only on 00d6acb5: recorded "Hyperthyroidism" → overactive,
  a doctor writes (correct; the card is for underactive).
- **Checked on screen** on 2da101ea (MANUAL_TESTING.md; "thyroid", type not
  recorded, 25 F): treated as underactive, mild, AI draft; pulse check line
  first in the ask list; "Resting pulse not known… Left out: Running";
  pulse-count advice; TSH in the readings line. Seen: "start gently" twice
  in the instructions (open repeated-lines item); her note "Pcos+" not
  taken as a condition (AI concern only).

## Built: the asthma card (POC, 2026-11-21)

- Row in `data/condition_cards.csv` for `asthma_controlled|asthma_any`:
  needs **SpO2** (30 days). Missing → "SpO2 not known (no SpO2 reading in
  the last 30 days): vigorous exercise left out until a reading is
  available."; ask "check a resting SpO2 before approving (below 94%: a
  doctor decides)"; stop signs with no reading: chest tightness, cough at
  night, waking at night (GINA control questions; plain cough is not, so a
  cold doesn't stop the plan). No card advice: the asthma `patient_advice`
  already says carry the inhaler. Source: research/ASTHMA.md.
- Tests: 4 new in `tests/test_cards.py`; `tests/test_asthma.py`'s normal
  readings given a SpO2. 534 pass.
- Checked read-only (rules, in memory) on P2 069d26fe and P3 30ca6dbf:
  the SpO2 check line right after the provisional line.
- **Checked on screen** (P2, P3): the SpO2 check line, "SpO2 not known…
  Left out: Running", no number. Seen in P2, not from the card: the
  evidence `health_history: "asthma"` beside `health history: "asthma"`
  (the AI's raw field name is not in `agent/routing.py` `_WHERE_WORDS`);
  the AI repeats the pulse concern (repeated-lines item).

## Built: the obesity card (POC, 2026-11-21)

- Row in `data/condition_cards.csv` for `obesity`: needs a **BMI** (now a
  card reading: `store/plans.py` `bmi_reading()`, the latest weight and
  height, any date, added to the assessment's readings in
  `agent/assess.py` and the chat's in `agent/nodes.py`). Missing (obesity
  from "obese" in a diagnosis, no height or weight) → "BMI not known (no
  height or weight recorded): floor and high-impact exercises left out
  until a BMI is available."; ask "measure height and weight before
  approving". A conflicting height is already asked about (fix 08).
- Also: `agent/routing.py` `_WHERE_WORDS` words the AI's raw field names
  (`health_history`…), so P2's asthma evidence isn't shown twice.
- Tests: 4 + 1 new; 539 pass. P4 (BMI 31.2) read-only: no card action.

## Built: the back card and the knee and hip card (POC, 2026-11-21)

- **Card format:** a card with no `needs` always applies (its question,
  advice and stop signs; no leave-out). `store/cards.py` `needed()`,
  `store/seed.py`.
- **Back** (`chronic_back_pain|herniated_disk|degenerative_disc|
  spinal_stenosis|spondylosis`): first in the ask list "Back red flags:
  numbness around the bottom or groin, a change in bladder or bowel
  control, or pain at night with weight loss or fever? Any of these: a
  doctor first."; stop signs: saddle numbness, loss of bowel control,
  bowel / stool incontinence (leg weakness and bladder are already warning
  complaints). Night pain alone: asked, not a stop.
- **Knee and hip** (`arthritis_knee|arthritis_hip`): first in the ask list
  "Is the knee or hip hot, red or swollen, or does it lock or give way?
  Hot, red and swollen: a doctor first."; stop signs: hot / red / warm and
  swollen. Swelling alone (common in osteoarthritis): not a stop.
- Source: research/JOINT_AND_BACK_PAIN.md (red flags "general knowledge, to
  confirm with the doctor"), NICE NG226. Tests: 4 new; 543 pass.
- Checked read-only on 882c28d0 (knee, MANUAL_TESTING.md): the knee question
  right after the provisional line.
- **Checked on screen** (882c28d0): the knee question right after the
  provisional line; also the 16a pulse concern (106, 99). Seen: a boil on
  the buttock (10 Oct) is in the AI's summary but not a condition: it is
  older than the 30-day skin-infection window (correct); the skin card can
  ask about it.

## Built: the skin cards (POC, 2026-11-21)

- Two no-reading cards, questions only, in `data/condition_cards.csv`:
  `skin_fungal|skin_dermatitis` "Are the hands sore or cracked? Wall
  Push-up puts weight on them: if so, leave it out." (open item 4, P5);
  `skin_fungal` "Any boil, pus or spreading redness now? That is an
  infection: a doctor first." (882c28d0's boil). No stop words: the record
  rarely says where the skin problem is, and an old boil may have healed.
- Tests: 3 new; 546 pass. **All planned cards are built.**
- **Checked on screen:** P5 1123000d: the hands question after the sugar
  order line, no boil question (dermatitis); 882c28d0: the knee, hands and
  boil questions in that order; the AI also raised the boil as a concern.

## Built: diabetes complication wordings (follow-up 8, POC, 2026-11-30)

- **Seen:** "Diabetic foot ulcer" matched only "diabetic" → `diabetes_any`,
  which can become sugar under control (supported), so the AI could draft
  walking for a foot ulcer. Gangrene, retinopathy, DPN and burning feet
  matched nothing.
- **`data/conditions.csv`:** new refer condition `diabetes_complication`,
  "Diabetes complication (feet or eyes)", with the research note for the
  doctor (foot ulcer or gangrene: no weight-bearing until healed;
  retinopathy: no vigorous, no breath-holding or straining, no head-down).
- **`data/condition_aliases.csv`** (11 rows): foot ulcer, ulcer foot,
  gangrene, gangrenous, retinopathy, NPDR, PDR → `diabetes_complication`;
  diabetic foot → `diabetes_any|diabetes_complication` (both: the longest
  match would otherwise drop "diabetic"); DPN, burning feet, burning foot →
  `neurological` (like the existing "neuropathy"). "Diabetic retinopathy"
  and "diabetic neuropathy" keep the diabetes, since "diabetic" is a separate
  match there. Bare "DR" left out: it also means doctor.
- No code change. Tests: `tests/test_diabetes_followups.py` (21); 567 pass.
- Not covered on purpose: amputation, "non-healing ulcer", "burning sensation
  in feet" (other word orders). Add rows if seen in real records.

## Built: blurred vision with diabetes (follow-up 9, option D, POC, 2026-11-30)

- **Seen:** blurred vision was no warning complaint, so it never stopped an
  AI draft; only the colleague's flag ("Visual symptoms with diabetes")
  showed it (bd8b445c, "blurr vission").
- **Why D:** in diabetes it means high sugar or eye damage (retinopathy:
  no vigorous exercise, straining or breath-holding; research/DIABETES.md),
  and a normal sugar reading doesn't rule out the eyes, so it isn't a card
  stop sign (those apply only while the reading is missing). Without
  diabetes it is usually not about exercise (glasses, eye infection).
- **`data/warning_complaints.csv`:** blur, blurr, blurred, blurring,
  blurry, blurriness → "Blurred vision" (whole words: covers "blurr
  vission", "blurring of vision", "vision blurry").
- **`agent/routing.py`:** like dizziness: `BLURRED_VISION_STOP_CODES` =
  `diabetes_controlled`, `diabetes`, `diabetes_complication` → severe
  reason; otherwise a concern ending "Please ask about it before
  approving" (so it also goes into the ask list). Prediabetes is not a stop.
- Same 6-month complaint window as every warning complaint: bd8b445c's May
  complaints are now too old to count.
- Tests: 12 in `tests/test_diabetes_followups.py`; 579 pass.

## Built: HbA1c in the diabetes name and evidence (follow-up 10, option A, 2026-11-30)

- **Seen:** with an HbA1c but no sugar reading, the card and the readings
  line used the HbA1c, but the condition still said "Diabetes, control not
  known (no recent sugar reading)", and the evidence didn't mention it.
- **Built (wording only):** `agent/routing.py` `_hba1c()`, used by
  `_resolve_markers()`. An HbA1c within its 90-day window
  (`data/time_windows.csv`): name "Diabetes, HbA1c 7.6% on 2026-10-01 (no
  recent sugar reading)" and the evidence line "HbA1c 7.6% on 2026-10-01
  (lab report, within 90 days)"; with a sugar reading too, only the
  evidence line. An older HbA1c: the name stays "control not known", the
  evidence says "HbA1c … is older than its 90-day window, so it is not used"
  (016e4c77).
- **Not changed:** the decision. An HbA1c never makes the patient "not under
  control" (no doctor cut-off in our research); HbA1c 10%+ is still only
  the reading rule (no vigorous).
- Tests: 5 in `tests/test_diabetes_followups.py`; 584 pass.

## Built: decided names in the rules draft (follow-up 11, 2026-11-30)

- **Seen:** with the AI down, the rules draft's reason read "Exercises
  chosen by the safety grid for: Sugar under control" (the plain name from
  `conditions.csv`) for a diabetic whose sugar is not known. The AI draft
  and the assessment already used the decided names.
- **Built:** `agent/draft.py` `build_draft()`: the label is built from the
  assessment's own condition names ("Diabetes, control not known (no recent
  sugar reading)", "BP above target (average 138/90 of 3 readings)"); the
  plain name only for a code with no decided name. The same label is in
  "No exercise is allowed for this patient: …". Exercises, doses and
  decisions unchanged.
- Tests: 3 in `tests/test_diabetes_followups.py`; 587 pass.

**All four diabetes follow-ups (8–11) are built.**

## Still to do in fix 16

**Cards**
1. ~~BP card~~ **built 2026-11-21** (see above).
2. ~~Thyroid card~~ **built 2026-11-21** (see above). Was: the resting pulse (the overactive check, now in code)
   and a TSH from lab reports (new lab name, like HbA1c); stop signs for an
   overactive thyroid (weight loss with a fast pulse, tremor).
3. ~~Asthma card~~ **built 2026-11-21** (see above). Was: SpO2 when missing (ask for a resting SpO2); the
   reliever question already exists.
4. ~~Obesity card~~ **built 2026-11-21** (see above). Was: a current height and weight; a conflicting height →
   "measure the height" first.
5. ~~Joints and back card~~ **built 2026-11-21** (see above). Was: no reading; the red flags and the ask items
   already in the data, gathered on one card.
6. ~~Skin card~~ **built 2026-11-21** (see above). Was: where the skin problem is (hands → ask before Wall
   Push-up, open item 4); the broken-skin question already exists.
7. ~~Card format~~ **built 2026-11-21**. Was: allow a card with no reading (joints, skin): red flags,
   asks and advice only.

**Diabetes card follow-ups**
8. ~~Complication wordings with no alias today~~ **built 2026-11-30**, see
   below (`research/DIABETES.md` §4): foot ulcer, diabetic foot, gangrene,
   retinopathy (not "DR": it also means doctor), DPN, burning feet → a
   doctor writes the plan.
9. Blurred vision with diabetes: stop or concern (`QUESTIONS_FOR_DOCTOR.md`
   §4).
10. An HbA1c in the record should show in the diabetes evidence (today the
    name still says "no recent sugar reading" when only an HbA1c exists).
11. The rules draft's reason says "Sugar under control" (the condition's
    plain name, not the decided "control not known"): seen when the AI is
    down. Use the decided names.

**Testing and sign-off**
12. A fixed test set: about 30–50 real patients across the carded
    conditions, with the expected result per patient, run with the
    in-memory harness after every card change.
13. The doctor signs off the cards and the expected results; the manager
    agrees the approach (message drafted 2026-11-21).
14. On screen after a restart: P4, P5 (diabetes card), P1, P2 (16a's pulse
    and weight concerns).
