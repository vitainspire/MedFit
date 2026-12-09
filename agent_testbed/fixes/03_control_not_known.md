# 03. BP from the average of recent readings; "control not known" without evidence

Manager's ID: B2 (and R3 in part) · Size: small · Status: **built 2026-11-20**

## Problem

BP and asthma were called "under control" when nothing bad was found, even
when the record was too short to say. BP was decided by the latest
reading alone.

## Seen in

- **P1 (BP):** "BP under control" because the latest reading, 133/87
  (10 Oct), wasn't flagged high. Earlier: 130/90 (17 Sep), 150/93 (29 Aug).
  The colleague's flag: "BP at/above 140/90 at 6 of 11 readings".
- **P2 (asthma):** evidence said "no breathlessness or wheeze in the last
  6 months", but the record covers only 9 weeks (31 Jul – 3 Oct).
- **P3 (asthma):** the same line from **one** visit (26 Sep, a cold).

## Decided (2026-11-20)

**BP is the average of the readings on the latest 3 dates within 90 days**
(one reading per date: the clinic often has two records a day), not the
latest reading. Guidelines judge BP from the average of readings on 2 or
more visits (ESC 2024, ACC/AHA); one clinic reading varies by 5–10 mmHg.

| Average | Name for the doctor | Plan |
|---|---|---|
| Below 140/90 | BP under control | As before |
| 140–159 / 90–99 | BP above target (average 138/90 of 3 readings) | AI draft; the 140/90 reading limits (no holding or vigorous exercises) |
| 160/100 or above, or a critical BP flag | BP not under control | A doctor writes the plan (ACSM: clearance from 160/100) |
| Only 1 reading | BP, control not known (one reading in 90 days: 131/90) | AI draft; that reading sets the limits |
| None in 90 days | BP, control not known (no recent BP reading) | As before (treated as 140/90); an old reading of 160/100+ still means not under control |

This replaces "the latest reading flagged HIGH decides" (2026-10-23). A
single HIGH reading no longer sends the patient to a doctor on its own;
an average of 160/100 does. The doctor still approves every plan and sees
every reading.

**Asthma:** "under control" needs a record that covers the 6-month
complaint window with 2 or more visit dates. Otherwise "Asthma, control
not known (record: 6 visits, 2026-07-31 to 2026-10-03)", and the evidence
says "in the record", never "in the last 6 months". The safety decision
(which exercises) is the same either way.

Sugar is unchanged (the clinic's flags decide).

## Built

- `store/plans.py`: `latest_bp()` returns the average (with `count`,
  `from` and the `readings`); `reading_text()` says "138/90 (average of 3
  readings, 2026-08-29 to 2026-10-10)". The reading limits use the average.
- `agent/routing.py`: `_bp_control()` (the table above), `_record_span()`
  and `_resolve_asthma()` (asthma name); `finalize()` shows the names.
- `frontend/src/AgentPanel.jsx`: the readings line shows "average of 3
  readings, from … to …".
- Tests: BP cases in `tests/test_safety.py` (the average, 3 dates only,
  same-day records once, critical flag, one reading, the 140/90 limits),
  `tests/test_asthma.py` (short record, one visit, long record); old
  flag-based BP tests replaced. 422 pass.

## Checked on the real records (rules only)

| | Before | Now |
|---|---|---|
| P1 | BP under control | BP above target (average 138/90 of 3 readings); Wall Sit, Neck Hold, Running left out |
| P2 | Asthma under control | Asthma, control not known (record: 6 visits, 31 Jul – 3 Oct) |
| P3 | Asthma under control | Asthma, control not known (record: 1 visit, 26 Sep) |
| P4 | (no BP diagnosis) | Unchanged: one reading 131/90 sets the limits |

To see it on screen: restart (or push), then "Generate again".
