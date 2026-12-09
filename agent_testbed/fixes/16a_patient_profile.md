# 16a. A clean patient profile (step 0 of fix 16)

Status: **built 2026-11-21** (see "Built" at the end)

## Why

The patient's data is cleaned in many places, added patient by patient:
`app/clinic_api.py` (parsing, same-day merge, typed over scanned),
`agent/conditions.py` (aliases, time windows), `store/plans.py` (BP average,
reading windows), `agent/routing.py` (height, control status) and
`agent/assess.py` (what the AI reads). Each rule cleans what it needs, its
own way.

Instead: **one clean profile per patient**, built once, read by everything
(the rules, the condition cards, the AI, the doctor's side panel).

## The one rule: never invent a value

We don't fill a missing reading with an average or a typical value. A
filled-in sugar of 120 would look measured, and every rule and the AI would
trust it. In this clinic a reading is usually missing because nobody
measured it, and that is information: order the test.

So every field carries its **status** with its value:

| Status | Meaning | Example |
|---|---|---|
| `measured` | Several readings within the window (BP: the average of the latest 3 dates) | BP 138/90, average of 3, 29 Aug – 10 Oct |
| `one_reading` | Only one reading within the window | BP 131/90 on 6 Oct (P4) |
| `conflicting` | Readings disagree more than they should | Height 158 and 165 cm (P1) |
| `too_old` | Readings exist, all older than the window | SpO2 99% on 26 Sep, window 30 days (P3) |
| `missing` | Never recorded | Sugar for 12 of 13 diabetes test patients |
| `assumed` | Missing, so a rule uses a worst-case value, marked as assumed, that only makes the plan stricter | BP treated as 140/90 for a BP patient with no reading |

What a missing value **means** is not decided here. The condition card
decides: missing pulse doesn't matter for a diabetic with sugar recorded;
missing sugar does (fix 16).

## The fields

| Field | From (API) | Window | Cleaning today | Status rules |
|---|---|---|---|---|
| Age, sex | `/summary`, `/demographics` | — | Adults only | `missing` if not given |
| Height | visit vitals | any | 100–220 cm kept | `conflicting` if heights differ by more than 2 cm (fix 08); the latest is used |
| Weight | visit vitals | any | — | **New:** `conflicting` when a reading jumps and comes back (P1: 71 kg between 78 and 77) |
| BMI | weight ÷ height² | any | Latest weight and height | Takes height's status: BMI shown both ways when `conflicting` |
| BP | visit vitals | 90 days | Average of the latest 3 dates, one reading per date (fix 03) | `measured`, `one_reading`, `too_old`, `missing`; `assumed` 140/90 for a BP patient |
| Sugar | visit vitals + lab reports (fasting, random) | 90 days | The highest when tested twice | Same statuses; **no `assumed` today** (the fix 16 diabetes card adds it) |
| HbA1c | lab reports | 90 days | **Not read today** (016e4c77's 7.6% is ignored) | **New field** |
| Hb | lab reports only (never a vital) | 180 days | The lowest when tested twice | Same statuses |
| SpO2 | visit vitals | 30 days | Plausible range | Same statuses (fix 05: `too_old` is never cited) |
| Resting pulse | visit vitals | 30 days | Plausible range | Same statuses; **new:** the trend (P1: 80 → 90–96; P2: about 100 at 3 visits) |
| Conditions | recorded list, health history, diagnoses, complaints | per condition (`time_windows.csv`) | Aliases → our codes; longest match wins | Per condition: `recorded`, `diagnosed`, `complaint_only`, `too_old` |
| Complaints | visits | 183 days | Typed over scanned; original wording kept | Warning words → stop or concern |
| Medicines | latest prescription | course length, else 90 days | Ended courses left out (fix 04) | For the AI only; no rules (our no-medicines decision) |
| Visits | timeline | — | Records of one date merged (fix 10) | Number of dates and the latest date → `thin` record (fix 12) |
| Doctor's note | latest prescription | — | — | Shown to the AI so the plan never contradicts it |
| Colleague's flags and screening | `/summary` | 183 days | Medicine flags left out | Shown as they are, labelled as hers |

## Inconsistencies we know, and where each is handled

| Inconsistency | Seen in | Handling |
|---|---|---|
| Two records on one date | P1, P2 | Merged into one visit (fix 10) |
| Scanned papers overwrite the typed record | 0017c9d8, 016e4c77 | Typed wins; scan fills only an empty field (known issue #14) |
| Impossible readings | — | Outside the plausible range → dropped |
| Heights differ | P1, P2 | `conflicting`, shown to the doctor (fix 08) |
| One weight far from the others | P1 (71 kg) | **New:** `conflicting` |
| Misspellings ("stikness", "Reecalcitrant", "buttucs") | P1, P2, P3 | Original words kept and shown; aliases cover the common forms |
| Same condition, many wordings ("Htn", "HT", "hypertension") | all | Aliases → one code |
| Lab names and units vary ("Glucose", "RBS", "FBS") | 016e4c77 | Lab name list; the unit must match |
| Language not recorded | P2, P5 | Not handled (decision I3, CEO) |
| A complaint matched to the wrong visit, wrong flags | P1 (A5), P3 (A3) | The colleague's API: reported to her, not fixed on our side |

## What changes in the code (when built)

1. One function builds the profile from the record: `build_profile(context,
   today)`, with every field as `{value, status, date, source}`. Mostly the
   existing cleaning, moved into one place.
2. The rules, the cards (fix 16) and the side panel read the profile.
3. The AI gets the same statuses in words ("sugar: missing, never
   recorded"; "BP: one reading, 131/90 on 6 Oct"), so it never guesses.
4. Behaviour changes only where marked **New**: HbA1c read from lab
   reports, the weight check, the pulse trend. Everything else should give
   the same result as today: the 489 tests must still pass.

## To decide

- Weight check: how far counts as "far" (proposal: more than 5% from the
  median of the other readings).
- Pulse trend: proposal: resting pulse 90 or above at 2 or more visits in
  the last 6 months → a concern and an ask item ("cause of the fast
  pulse?"). Readings older than the 30-day window count for the trend
  only, never for the limits.
- HbA1c window: 90 days, like sugar.

## Built (2026-11-21)

Read-only and in memory: nothing is written to the API, the clinic DB or
the temp DB.

- `agent/profile.py` (new): `build_profile()` gives every field
  `{status, value, date, text}`; `profile_text()` the same in words. It
  **reuses** the rules' own functions (`store/plans.py`: `latest_bp`,
  `latest_readings`), so the profile and the rules can't disagree. The
  existing rules keep their own (tested) calculations for now; the condition
  cards (fix 16) will read the profile.
- **HbA1c** read from lab reports (`app/clinic_api.py` `_LAB_KEYS`: HbA1c,
  A1c, glycated / glycosylated haemoglobin, unit %), a reading like the
  others (`store/plans.py`, 90 days, plausible 3–20%; `data/time_windows.csv`
  row `hba1c,reading,90`; `store/seed.py`; the doctor screen's readings line).
  No rule uses it yet (the diabetes card will).
- **Weight slip:** decided differently from the first proposal (5% from the
  median would also flag a real, steady loss): a weight more than 5% from
  **both** its neighbours, while those two agree within 5%. A steady loss
  or gain is never flagged. A concern for the doctor.
- **Fast pulse:** 90/min or above at 2 or more visit dates within the
  complaint window (183 days): a concern, also in "Ask before approving".
  Never a limit (the 30-day reading window is unchanged).
- **The AI** reads `readings` (the profile in words) in the record; the
  prompt says a missing or too-old reading must never be assumed.
- Tests: `tests/test_profile.py` (14 new); one readings test updated
  (HbA1c in the list). 503 pass.

**Checked on the real records** (read-only, from the API, no AI):

| | Profile | New concerns |
|---|---|---|
| P1 | Height conflicting (158 / 165); weight 78, slip 71 on 10 Jul; BMI 31.2 (check the height); BP 138/90 average of 3; sugar, HbA1c, Hb missing; SpO2, pulse too old | Weight slip 71 kg; pulse 90+ at 4 visits (90–96, 20 Jul – 10 Oct) |
| P2 | Height conflicting; BP 117/79 average of 3; sugar missing | Pulse 90+ at 4 visits (90–101, 31 Jul – 21 Sep) |
| P4 | BP one reading 131/90; sugar, HbA1c missing | — |
| 016e4c77 | HbA1c 7.6% (6 Aug) now read: too old (over 90 days); Hb one reading 12.3 | — |

This closes open item 3 of `TEST_RUN_2026-11-21.md` (pulse trend).
