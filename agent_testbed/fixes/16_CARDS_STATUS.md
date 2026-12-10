# Condition cards: status and how to build the next one

Last updated: 2026-11-30. Background and details: `16_condition_cards.md`
(the idea, the diabetes build, the open list) and `16a_patient_profile.md`
(step 0).

## What a card is

One card per condition, written once from our research, stored as data
(`backend/data/condition_cards.csv`, loaded into the temp DB table
`condition_cards` at startup). A card says:

| Column | Meaning | Diabetes example |
|---|---|---|
| `condition` | Condition code(s), `a\|b` | `diabetes_controlled` |
| `needs` | The reading the condition needs | `sugar` |
| `counts_also` | Readings that count instead | `hba1c` |
| `if_missing` | What to leave out while the reading is missing (an exercise property) | `intensity=vigorous` |
| `missing_note` | What the doctor sees about it | "Sugar not known (…): vigorous exercise left out until a reading is available." |
| `ask` | First item of "Ask before approving" | "…order a fasting sugar or HbA1c, then Generate again." |
| `advice` | A line for the patient while missing | "If you have a sugar meter, check it before you exercise…" |
| `stop_signs` | Complaint words that send the patient to a doctor while missing | thirst, passing urine often… |
| `stop_reason` | The severe reason shown (`{date}`, `{complaint}`) | "No recent sugar or HbA1c reading, and signs of high sugar…" |
| `note` | Source and reasoning | research/DIABETES.md… |

**Rule (decided 2026-11-21): a missing reading is never given a number.**
It stays "not known"; the card leaves exercises out instead.

The rest of a condition's knowledge already lives in other data files and
stays there: `safety_grid.csv` (verdict per exercise), `reading_rules.csv`
(limits by value), `conditions.csv` (`patient_advice`),
`ask_before_approving.csv` (questions), `time_windows.csv` (windows).

## Done

| | What | Status |
|---|---|---|
| Step 0 (16a) | Patient profile: every reading with a status (measured, one reading, too old, conflicting, missing); the AI gets it in words; HbA1c read from lab reports; weight slip and fast-pulse concerns | **Built and checked** on screen and with the AI (2026-11-21) |
| **Diabetes card** | No sugar or HbA1c in 90 days → "Sugar not known", no vigorous exercise, order a fasting sugar or HbA1c, sugar-meter advice, thirst / passing urine often → doctor. HbA1c 10%+ → no vigorous | **Built (POC) and checked** on screen (P4, P5, 26fde3bc) and with the AI (P2, P4, 016e4c77) |
| Quote fix | AI quotes are checked against the record only, never our readings summary | Built and checked (P4) |
| **BP card** | No BP in 90 days → "BP not known (…): holding and vigorous exercises left out until a reading is available" (replaces "treated as 140/90"; `ASSUMED_BP` removed, `BP_TARGET` is the 140/90 threshold only); "No BP reading in the last 90 days: check BP before approving" first in the ask list; BP-machine advice for the patient (180/110 or above: don't exercise). Repeat BP (one reading) stays a reading rule, not a card item: it also applies with no BP diagnosis (P4). Card format: `if_missing` may list several leave-outs (`a=x;b=y`), and `bp_any` is allowed as a code | **Built (POC) and checked** on screen (011f5bcd) and with the AI in memory (011f5bcd, 016e4c77, P1 unchanged) |

| **Thyroid card** | Underactive thyroid (`hypothyroid`, incl. "type not recorded"): no resting pulse in 30 days and no TSH in 90 → "Resting pulse not known (…): vigorous exercise left out until a reading is available"; "check the resting pulse before approving (90/min or above: possibly overactive…)" in the ask list; pulse-count advice for the patient; tremor, shaking, weight loss, heat intolerance, excessive sweating, racing heart with no reading → doctor. TSH read from lab reports (mIU/L = uIU/mL); TSH 10+ → no vigorous (POC) | **Built (POC)**; **checked on screen** (2da101ea): pulse check line first, "Resting pulse not known… Left out: Running", pulse-count advice, TSH in the readings line |

| **Asthma card** | Asthma (`asthma_controlled`, incl. "control not known"): no SpO2 in 30 days → "SpO2 not known (…): vigorous exercise left out until a reading is available"; "check a resting SpO2 before approving (below 94%: a doctor decides)" in the ask list; chest tightness or night symptoms (cough at night, waking at night) with no reading → doctor (plain cough is not). No new patient advice ("carry your inhaler" already there) | **Built (POC) and checked on screen** (P2, P3): SpO2 check line first, "SpO2 not known… Left out: Running" |

| **Obesity card** | Obesity found from the doctor's words ("obese") with no height or weight: "BMI not known (…): floor and high-impact exercises left out until a BMI is available"; "measure height and weight before approving" in the ask list. BMI is now a card "reading" (`store/plans.py` `bmi_reading()`, any date, like the BMI rules) | **Built (POC)**; tests only; P4 (BMI measured) checked read-only: no card action, as expected. No patient in our files has "obese" with no BMI |
| `health_history` fix | The AI's raw field names (`health_history`, `history_other`, `condition_list`, `older_complaints`) worded like the rules' lines, so an evidence line isn't shown twice (P2) | Built, 1 test |

| **Back card** (no reading) | Back codes: "Back red flags: numbness around the bottom or groin, a change in bladder or bowel control, or pain at night with weight loss or fever? …a doctor first" first in the ask list; saddle numbness or loss of bowel control in a complaint → doctor. Night pain alone is asked, not a stop | **Built (POC)**; tests only (no back patient in our files that isn't severe) |
| **Knee and hip card** (no reading) | "Is the knee or hip hot, red or swollen, or does it lock or give way? …a doctor first" first in the ask list; a hot or red, swollen joint in a complaint → doctor. Swelling alone is not a stop | **Built (POC) and checked on screen** (882c28d0): the knee question right after the provisional line |
| Card format | A card with no `needs` always applies: its question, advice and stop signs, no leave-out | Built |

| **Skin cards** (no reading, questions only) | Fungal or dermatitis: "Are the hands sore or cracked? Wall Push-up puts weight on them: if so, leave it out." Fungal: "Any boil, pus or spreading redness now? That is an infection: a doctor first." No stop words (an old boil may have healed) | **Built (POC) and checked on screen** (P5: hands question, no boil question; 882c28d0: knee, hands, boil questions in order) |

**All planned cards are built.** Tests: 546 pass (`tests/test_profile.py`, `tests/test_cards.py`).

## To do

**Cards:** all planned cards are built (diabetes, BP, thyroid, asthma, obesity, back, knee and hip, skin). Checked on screen: all except obesity and back (no patient in our files can show them; tests only).

**Diabetes follow-ups**

8. ~~Complication wordings with no alias~~ **built 2026-11-30 (POC)**: new
   refer condition `diabetes_complication` ("Diabetes complication (feet or
   eyes)") for foot ulcer, ulcer foot, diabetic foot, gangrene, gangrenous,
   retinopathy, NPDR, PDR; DPN, burning feet / foot → `neurological` (like
   neuropathy). "Diabetic foot" carries both codes so the diabetes isn't
   lost (the longer phrase would hide "diabetic"). Bare "DR" left out (also
   means doctor). Data only; tests: `tests/test_diabetes_followups.py` (21);
   567 pass. Not yet checked on real records.
9. ~~Blurred vision with diabetes: stop or concern~~ **built 2026-11-30
   (option D, POC)**: a warning complaint ("Blurred vision": blur, blurr,
   blurred, blurring, blurry, blurriness) that stops an AI draft only with
   diabetes (`diabetes_controlled`, `diabetes`, `diabetes_complication`);
   anyone else: a concern, asked before approving. Like dizziness
   (`agent/routing.py` `BLURRED_VISION_STOP_CODES`). Tests: 12 more in
   `tests/test_diabetes_followups.py`; 579 pass.
10. ~~Show an HbA1c in the diabetes evidence~~ **built 2026-11-30 (option
    A, wording only)**: no sugar reading but an HbA1c within 90 days → name
    "Diabetes, HbA1c 7.6% on <date> (no recent sugar reading)"; the HbA1c
    is added to the diabetes evidence (also with a sugar reading); an older
    one is mentioned as too old. No decision changes (`agent/routing.py`
    `_hba1c()`). Tests: 5 more in `tests/test_diabetes_followups.py`; 584
    pass.
11. ~~The rules draft's reason says "Sugar under control"~~ **built
    2026-11-30**: `agent/draft.py` `build_draft()` takes the names the
    rules decided (`assessment["conditions"]`), the table's plain name only
    for a code without one. Also used by "No exercise is allowed for this
    patient: …". Wording only. Tests: 3 more in
    `tests/test_diabetes_followups.py`; 587 pass. **Checked on screen**
    (P5, AI switched off with a wrong `LLM_MODEL`).

**Testing and sign-off**

12. A fixed test set of 30–50 patients across the carded conditions, with an
    expected result each, run after every card change.
13. The manager agrees the approach (message drafted 21 Nov); a doctor
    signs off the cards.

**Smaller open items** (from `TEST_RUN_2026-11-21.md`): the AI's why lines
can drop the research line (Wall Push-up); the same line shown more than
once (provisional, height, leg pain, pulse repeated by the AI); BMI 25–29.9
cut-off (doctor question).

## How to build a card (the process we follow)

1. **Research:** take the values from `research/<CONDITION>.md`. Where the
   research has no number, use a POC value from it and mark it "not
   clinically reviewed". No medicine rules.
2. **Data first:** add the card's row to `backend/data/condition_cards.csv`
   (and any `reading_rules.csv`, `ask_before_approving.csv`,
   `time_windows.csv` rows it needs). A missing reading → `if_missing` +
   `missing_note`, never a number.
3. **Code only if the format can't express it** (e.g. a card with no
   reading, or a new lab name in `app/clinic_api.py` `_LAB_KEYS`). Keep it
   in `store/cards.py`; no per-patient code.
4. **Tests:** add tests in `backend/tests/test_cards.py`; run the whole
   suite (`.venv\Scripts\python -m pytest` from `backend/`). All must pass.
5. **Read-only check on real records:** rules only, and then the full
   pipeline with the AI, with every database session pointed at an
   in-memory copy of our CSVs (nothing written to the temp DB, the clinic
   DB or the API). Scripts used on 21 Nov: `card_check.py` (rules only) and
   `ai_check.py` (with the AI), kept in the session scratchpad; rebuild them
   from this description if gone.
6. **On screen:** restart the backend (new tables load at startup), then
   "Generate again" for the patients the card affects; paste the drafts
   and compare.
7. **Docs:** a "Built" section in `16_condition_cards.md`, this file's
   tables, and `fixes/README.md`.

## Test patients

| Patient | ID | Use for |
|---|---|---|
| P1 | 6959e408-f855-4f21-82b7-87a346012529 | BP above target, obesity, tinea; pulse and weight concerns |
| P2 | 069d26fe-5bd8-4020-8fbe-5d473d44ce83 | Asthma, tinea; pulse concern |
| P3 | 30ca6dbf-b0cc-4ebd-acf4-32eca41a1f53 | Asthma, age 66, one visit |
| P4 | 03cf014c-6e1d-4ad9-8702-2227bb767ee6 | Diabetes with no sugar, obesity, one BP reading |
| P5 | 1123000d-f824-4e54-8d9e-2c6823f086c3 | Diabetes with no sugar, dermatitis |
| | 26fde3bc-f28f-4924-8095-1102ff1f5519 | Diabetes **with** a sugar reading (no card action) |
| | 016e4c77-97b3-415f-a621-e15a8813d31d | HbA1c in a lab report (too old); severe |
| | 882c28d0-ccdf-49aa-9bb0-3f40fa4d1efa | Knee pain, 63 F, moderate: the knee card's test (from MANUAL_TESTING.md) |
| | 011f5bcd-45e7-40de-afcd-6e4217b5e0ac | Diabetes and BP with **no BP reading at all**: the BP card's test |
| | 00d6acb5-e338-49c8-a8cd-8983280a884e | Recorded *Hyperthyroidism* + diabetes: doctor writes (not an underactive-card test) |
| | 2da101ea-0bd9-4598-b939-0aef0ff3533c | Thyroid, type not recorded (treated as underactive), moderate: the thyroid card's test (from MANUAL_TESTING.md) |
