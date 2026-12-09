# 05. Bug: the asthma check uses an SpO2 reading that is too old

Manager's ID: A8 · Size: small · Status: **built 2026-11-20**

## Problem

Each reading has a time window (`data/time_windows.csv`; SpO2: 30 days).
The readings line correctly says SpO2 is "none recent". But the asthma
check (`agent/routing.py`, `_latest_spo2`) takes the newest SpO2 with no
date check, and cites it as evidence.

## Seen in

- **P3:** readings: SpO2 none recent (26 Sep is older than 30 days).
  Asthma evidence: "SpO2 99% on 2026-09-26".

## Change

1. `_latest_spo2` uses the same window as the readings (`latest_readings`).
2. Like BP (decided 2026-11-16): an old **low** SpO2 (below 94%) still
   counts, so the rule doesn't get less strict. An old normal one is not
   cited; the line says "no recent SpO2 reading".
3. Test: SpO2 99% 55 days ago → not cited; SpO2 91% 55 days ago → still
   "not under control".

## Also asked (A8)

"Readings from the same date are labelled differently": P1's BP (10 Oct)
is recent while its SpO2 and pulse (same day) are "older". That is by
design: BP's window is 90 days, SpO2's and pulse's 30 days. No change; the
readings line could say each window, as it already does when none is
recent.

## Done when

P3's evidence no longer cites the 26 Sep SpO2.

## Built (2026-11-20)

- `agent/routing.py`: `_latest_spo2()` says whether the reading is within
  SpO2's window (`data/time_windows.csv`, 30 days); `_resolve_asthma()`
  cites it only then, else "no SpO2 reading in the last 30 days". An old
  reading below 94% still makes asthma "not under control", marked
  "(older than 30 days)".
- Tests in `tests/test_asthma.py` (3 new); 432 pass.
- Checked on the real records (read-only): P2 and P3 now read "no SpO2
  reading in the last 30 days" (before: "SpO2 98% on 2026-10-03" and
  "SpO2 99% on 2026-09-26").
