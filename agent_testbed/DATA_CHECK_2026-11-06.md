# Data check, 6 November 2026: the API's three endpoints, and is our data good?

We called the Patient Intelligence API live on the 28 test patients
(`AI_TESTING_2026-11-05.md`) to answer three questions:
1. Are summary, timeline and snapshot three endpoints, or one?
2. What can we use from the snapshot?
3. Is the data we use good enough?

Then we re-tested the snapshot problems we had found, to see whether the
colleague has fixed them. The background is in `SNAPSHOT_VS_SUMMARY.md`.

Read-only calls only. No AI was used, and nothing was written anywhere.

## 1. Three endpoints, but they overlap

| Endpoint | What it gives | Do we call it? |
|---|---|---|
| `GET /patients/{id}/summary` | JSON: age, sex, conditions, health history, visits, vitals, vital flags, medicines, the "can exercise" screening, **and a `clinical_snapshot` block** | Yes |
| `GET /patients/{id}/timeline` | One block of text: each visit written out (complaint, diagnosis, doctor's notes, medicines, follow-ups, lab results) | Yes |
| `GET /patients/{id}/snapshot` | JSON: `snapshot`, `clinical_course`, `brief`, `patient_types`, `visit_clusters`, `exercise` | No |

**The overlap:** the `clinical_snapshot` inside `/summary` is exactly the
same as the `snapshot` part of `/snapshot` (checked on 3 patients). The
screening (`exercise`, `patient_types`) is also in `/summary`. So `/snapshot`
only adds three things: `clinical_course`, `brief` and `visit_clusters`.

We make **2 calls per patient** (summary + timeline). `PATIENT_API_FINDINGS.md`
still says 3; that's out of date.

## 2. What we can use from the snapshot

| Part | Comes with | Use it? |
|---|---|---|
| `flags` (e.g. "Breathlessness with cardiovascular risk", "Missed follow-up", "Impossible vital reading") | `/summary` | **Yes, already used.** High and medium flags are shown to the doctor and the AI as information. They never decide the plan. |
| `exercise`, `patient_types` (the screening) | `/summary` | Already shown as a warning line only. It's research on who benefits, not a safety check. |
| `clinical_course` (short history, e.g. "BP 123/80 → 118/75") | `/snapshot` only | **Maybe, for the doctor chat only**, labelled as the colleague's summary. About 200 tokens. Never for plan decisions. |
| `visit_clusters` (the screening per visit) | `/snapshot` only | No |
| `brief` ("# AI Clinical Review") | `/snapshot` only | **No.** It's interpretation; the AI would copy its mistakes. |
| `active`, the `timeline` grid, `guideline` | `/summary` | No: see section 3. Our rules read the facts directly. |

**Decision:** keep summary + timeline for the agent. The snapshot's parts
are now with the colleague.

## 3. Re-test of the snapshot problems: fixed or not?

Re-called `/snapshot` on 0c2a35b2, 0575f4e7, 03cf014c and 11c3ad0b around
midday on 6 November, and compared with the copies from 5 November
(`testing/api_samples/`) and from this morning.

| # | Problem | Before | Now | Fixed? |
|---|---|---|---|---|
| 1 | `active` left out long-term conditions | 0c2a35b2: only "Skin condition"; 11c3ad0b: only "Gen weakness"; 03cf014c: only "Skin condition"; 0575f4e7: only "Myalgia" | 0c2a35b2: Type 2 diabetes, Hypertension, Osteoarthritis, Skin condition. 11c3ad0b: Asthma / COPD, Gen weakness. 03cf014c: Type 2 diabetes, Skin condition. 0575f4e7: Hypertension, Myalgia | **Yes** |
| 2 | "BP ≥140/90" alert when BP was never that high | 0c2a35b2 (128/82, 116/68) and 0575f4e7 (123/80, 118/75) both had it | 0575f4e7: no BP alert. 0c2a35b2: "BP at/above 130/80 target" (right: diabetic target, 128/82) and a new flag "BP improved; earlier readings raised" | **Yes**: the target now depends on the patient (130/80 with diabetes, 140/90 without) |
| 3 | Flag title and evidence disagreed (03cf014c) | Title "above 130/80", evidence "≥140/90" | Both say 130/80 | **Yes** |
| 4 | The brief says the knee is "not recorded since" (0c2a35b2) | "Not recorded since: Oa knee (last #2)" | Same line in the brief, though `active` now lists Osteoarthritis | **No** (brief only) |
| 5 | Tingling counted as a reason exercise helps (0c2a35b2) | "Benefits: Musculoskeletal, Neurological" | Same. The flag "Possible neuropathic symptoms" is still there too | **No** |
| 6 | A complaint cut off mid-sentence in the brief | "#3: … itching on both …." | Same in the Course line; the Evidence line has it whole | **No** (cosmetic) |
| 7 | `guideline.rows` empty | Empty for all 4 (version "2026-11-draft1") | Still empty | **Not started**: a placeholder for the colleague's guideline recommendations |

**In short:** the problems that mattered most (missing conditions in
`active`, wrong BP alerts) are fixed. What's left is in the brief and the
screening, which we don't use for plans. Items 4–7 are with the colleague.

## 4. Is our data good?

**Mostly yes.** We read the facts as the clinic recorded them (`/summary` +
`/timeline`), not anyone's interpretation. Where the data is weak, our rules
send the patient to a doctor; they never give a plan the patient shouldn't
get.

### What's good (28 test patients)
- BP reading: 27 of 28. Pulse and SpO₂: 28 of 28.
- Vital flags come with both severities, `ABNORMAL` (54) and `CRITICAL` (8),
  and the BP codes our rules look for (`BP_SYS_HIGH`, `BP_DIA_HIGH`).
- Conditions, health history, complaints and diagnoses all come through.
- Every condition the AI finds must quote the record word for word.

### Problems in the data

**1. Wrong temperatures make patients severe (4 of 28). Not fixed.**
- All 8 `CRITICAL` flags are temperature (`TEMP_C_CRITICAL`, 34.4–34.9 °C).
- The readings look like typing or unit errors: 92–94 °F, and "34.6 °F"
  (a °C value in the °F field).
- Patients: 0abd37c0, 021e5f6a, 02627342, 03690848. Each gets "doctor must
  write the plan" with the reason "Critical vital: TEMP_C_CRITICAL". Rechecked
  at midday: still the same.
- Safe, but these patients lose an AI draft because of a data error. First
  raised on 3 November (`WORK_SUMMARY_2026-11-03.md`).
- **To decide:** raise with the data team. Or stop temperature flags from
  deciding exercise plans; that makes the rules less strict, so it needs a
  go-ahead.

**2. Sugar is almost never recorded.**
- 1 of 28 patients has a sugar reading; none has Hb in the vitals (Hb
  sometimes appears in lab reports in the timeline).
- So most diabetics show "Diabetes, control not known (no sugar reading)",
  and the sugar and Hb rules rarely apply.
- A clinic-side gap, not ours.

**3. Conditions written only in doctors' notes are missed by the rules.**
- 0575f4e7: diabetes appears only in a note ("Old case of HT, DM not taking
  any treatment").
- The rules don't read notes on purpose: a note can also say "no DM". The
  doctor sees every note on screen.

### Not about the data, still open
- Nothing is clinically reviewed yet: the safety grid, reading limits,
  aliases and warning complaints all need a clinician's sign-off.
- The API's address changes on every restart. It was up all day today.

## Next

- Raise the temperature errors (section 4, item 1) with the data team.
- Snapshot items 4–7 (section 3) are with the colleague.
- Continue the AI testing list (`AI_TESTING_2026-11-05.md`).
