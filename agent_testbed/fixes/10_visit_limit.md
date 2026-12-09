# 10. Same-day duplicate visits hide older complaints

Manager's ID: B6 (the missed complaint) · Size: medium · Status: **built 2026-11-20** (A + B)

## Problem

The AI reads the latest 10 visits (`RECENT_VISITS` in `app/clinic.py`).
In the API data, one day often has two records (e.g. one for BP, one for
skin, or "Vitals — no consultation"). So 10 visits can be only 6 dates,
and a complaint from 4 months ago is not seen.

## Seen in

- **P1:** 20 visits on record. The latest 10 cover only 20 Jul – 10 Oct
  (6 dates). "Muscles pain in legs" (14 Jul) is the 11th, so neither the
  AI nor the doctor's summary mentions it. Leg pain on walking matters for
  an exercise plan.
- Also P1: the pulse was 80 in May–June and 90–96 since August. The older
  readings are outside the 10 visits too.

## Change, options

- A. **Merge same-day records into one visit** (`app/clinic_api.py`), so
  10 visits mean 10 dates. P1 would then reach back to 18 May.
- B. **Add a short "older complaints" list** to what the AI reads: every
  complaint from visits 11+ within the last 6 months (date + words only;
  no vitals or medicines), so nothing in the 6-month complaint window is
  missed. Small token cost.
- C. Raise `RECENT_VISITS` to 15–20. Simple, but more tokens per patient.
- Recommended: A + B.

Also (from B6): the rules scan complaints only for warning words (chest
pain, breathlessness…). Add muscle and leg pain words ("leg pain", "muscle
pain", "calf pain", "cramps on walking") to `data/warning_complaints.csv`
as **concerns** (shown to the doctor, not a stop).

## Done when

P1's assessment mentions the 14 Jul leg pain.

## Built (2026-11-20, A + B)

- **A** `app/clinic_api.py`: the 10-visit limit counts **dates**, not
  records; `merge_same_day()` joins the records of one date into one visit
  for the AI and the doctor chat (complaints and diagnoses joined with
  "; ", doctors with " / ", vitals combined, medicines and labs once). The
  latest-5 flag window counts dates too. The doctor's visit-history screen
  still lists every record. API source only: the clinic DB source
  (`app/clinic.py`, production) is unchanged; check it for same-day
  records when the DB is back.
- **B** `agent/assess.py` → `older_complaints()`: complaints of records
  beyond those 10 dates, within the complaint window (183 days), date and
  words only, sent to the AI as `older_complaints`; the prompt says to read
  them.
- **Leg pain:** `data/warning_complaints.csv` has a new column `stops`
  (yes for every existing row); 13 new wordings (leg pain, pain in legs,
  calf pain, muscle(s) pain, leg cramps, pain on walking…) labelled "Leg or
  muscle pain (ask: pain on walking?)" with `stops` = no: a concern for the
  doctor, never a stop (`agent/routing.py`). `store/models.py`,
  `store/seed.py`, `agent/conditions.py` carry the column.
- Tests in `tests/test_clinic_api.py` (4 new, 1 updated); 450 pass.
- Checked on the real records (read-only): P1's 10 visits now reach
  15 Jun (before: 20 Jul), so 14 Jul is in them; older complaints: 1 Jun;
  concern: "Leg or muscle pain (ask: pain on walking?) in the complaint on
  2026-07-14: "Muscles pain in legs". Not a stop on its own: please ask
  about it before approving." P2: 7 records → 6 visits. P3–P5: one visit
  each, unchanged.
