# Work summary, 10 November 2026

## In short

Today we tested the agent on more real patients and fixed what testing
found:
- **14 more patients tested; 21 of 28 done, all correct.** Every patient who
  needed a doctor was sent to one, for reasons backed by their record.
- **Fixed:** the AI kept saying "recent BP readings are missing" when the
  patient had one.
- **Fixed:** the doctor's screen could show the previous patient's plan
  after switching patients.
- **Fixed:** two gaps in our wording list ("ACS", a heart condition, and
  "joints pain").
- **A question for you:** how far back the agent should look at readings
  (the "window"). Details in section 4.

As always, **nothing reaches a patient until a doctor approves the plan**.
No safety rule was made less strict today (the wording fix only adds
conditions, so it is stricter).

## 1. Testing progress

We test 28 real patients from the Patient Intelligence API: 10 with asthma,
10 with diabetes, 10 with hypertension (2 are on two lists). For each one we
compare what the app decided with what the patient's record says.

| | Patients |
|---|---|
| Tested and correct | 21 (14 today) |
| Left to test | 7 (asthma) |
| Wrong results | 0 |

The diabetes and hypertension groups are finished. A new file, `TESTING_CHECKLIST.md`, lists
every patient ID as done or to test. Full results are in
`AI_TESTING_2026-11-05.md`.

**Tested today:**

| Patient | Result | Why |
|---|---|---|
| 11c3ad0b | Doctor must write | BP 128/94 flagged high |
| 011f5bcd | Doctor must write | Heel pain (plantar fasciitis): not a condition we cover |
| 0575f4e7 | Doctor must write | Breathlessness while walking, age 65 with BP |
| 00d6acb5 | Doctor must write | Thyroid: not a condition we cover |
| 035a8857 | Doctor must write | Fresh injury, and BP 166/82 |
| 00e674b6 | Doctor must write | BP 162/90, spinal cord problem, chest heaviness |
| 01d3b1b1 | Doctor must write | BP 175/94, dizziness at age 75 |
| 021e5f6a | Doctor must write | Chest pain (also a temperature data error; still severe without it) |
| 02627342 | Doctor must write | BP 146/83 (also a temperature data error; still severe without it) |
| 03690848 | Doctor must write | Pain in many joints, dizziness, tingling (also a temperature data error; still severe without it) |
| 03b43fae | Doctor must write | Dizziness, with BP (his doctor noted low BP) |
| 0428b1a2 | Doctor must write | COPD, chest pain (two alias gaps found: see section 3) |
| 069d26fe | **AI draft** (mild) | Asthma under control; 4 exercises, all safe at the starting doses |
| 0d23d4bb | Doctor must write | Asthma attack (exacerbation), breathlessness, chest pain |

Thirteen went to the doctor, each for real reasons in their record. One
(069d26fe) got an AI draft, which passed every safety check.

## 2. Fixed: "recent BP readings missing" when there was one

**Problem:** in 5 patients, the assessment told the doctor "Missing: recent
BP readings", although a BP reading from the last 1–2 months was right there.
A doctor would learn to ignore that line.

**Why:** the AI's instructions gave "no recent BP reading" as the only
example of missing information, so the AI kept repeating it.

**What we did:**
1. Changed the AI's instructions: "missing" means not in the record, and a
   reading from the last 90 days counts as recent. This fixed 2 of 3 retests.
2. Added a small check in the code: a "missing BP" or "missing sugar" line
   is removed when the patient has that reading from the last 90 days. A
   true line stays (e.g. a diabetic with no sugar reading at all).

**Result:** retested, the wrong line is gone and the true one still shows.
It never changed a plan decision (display only). No extra AI cost. All 209
automatic tests pass.

## 2a. Fixed: the doctor's screen showed the previous patient's plan

**Problem:** after switching from one patient to the next, the right-hand
panel showed the new patient, but the plan draft and the visit history
still showed the previous patient. In that state a doctor could approve a
draft believing it was for the wrong patient. The saved data was always
right; only the screen was wrong.

**Why:** two parts of the screen reload when the patient changes but kept
the old patient's data while loading, and a slow, late reply for the old
patient could overwrite the new one.

**What we did:** each part of the screen now starts fresh for every patient
(a 2-line change in the testbed screen). Retested: every panel shows the
same patient.

## 3. Things we noticed

- **Two gaps in our wording list (to fix; small data change).** The clinic
  wrote "COPD/ ACS" for one patient (0428b1a2). "ACS" (acute coronary
  syndrome) is a heart condition, but our list doesn't have that
  abbreviation, and the AI missed it too. And "Multiple Joints pain"
  (plural) didn't match our "joint pain". This patient still went to the
  doctor (COPD and chest pain), but someone with nothing else could be
  missed. **Fixed:** 3 rows added to the wording list ("ACS", "acute
  coronary syndrome", "joints pain"); this only makes the agent stricter.
- **Low BP:** one doctor wrote "hypotension" (low BP) for a hypertension
  patient. We only have limits for high BP. Added to the doctor questions.
- **Underweight:** two older patients (BMI 17.2 and 18.3). We have no rule
  for underweight. Added to the doctor questions.
- **Thyroid and heel pain** are the most common reasons a patient goes to
  the doctor only because we don't cover the condition (3 of today's
  patients). Good candidates for the next research, as we did for asthma.
- **Doctors' notes sometimes already prescribe exercises.** One note (in
  Hindi) says "stand on your toes", which is our Calf Raise. Showing such
  advice next to the plan editor could help the doctor.
- **Missing data is accepted.** Many records have no sugar reading, or a
  condition written only in a note. If it isn't recorded, the agent can't
  use it; the doctor still sees the notes on screen.
- Small display points: a condition sometimes shows twice; one label shows
  a technical field name. Cosmetic.

## 4. Question: how far back should the agent look? (the window)

Different parts of the agent look back different lengths of time today:

| What | How far back | Can the doctor change it? |
|---|---|---|
| Readings that limit the plan (BP, sugar, SpO2, pulse) | 90 days | Yes: can include up to 6 months or 1 year |
| Lab results (e.g. haemoglobin from a report) | 6 months | Yes: up to 1 year |
| Whether BP or sugar is "under control" | The latest reading, however old | No |
| Warning complaints (chest pain, dizziness, breathlessness…) | 6 months | No |
| Diagnoses (injury, surgery, pregnancy…) | Last 10 visits, however old | No |

**If the doctor wants more than 90 days (works today):** older readings
can only make the plan stricter, never looser. An old BP counts only if it
was high (140/90 or above). So this is safe.

**If the doctor wants less than 90 days (not possible today):** for
example, only readings from the last 30 days, because BP can change a lot in
three months. Issues:
- Many patients would have **no reading** in that window (most of our test
  patients were last seen 1–4 months ago).
- A BP patient with no reading gets our cautious default (treated as
  140–159/90–99: fewer exercises). So a shorter window makes plans
  **stricter**, which is safe, but more patients get the narrower plan.
- Patients without BP who have no reading get **no reading limit at all**.

**Issues with the windows as they are:**
1. **The two BP checks disagree.** "Under control" uses the latest reading
   however old, while the plan limits use only 90 days. One patient
   (11c3ad0b) showed "no readings in the last 90 days" next to "BP not under
   control" from a reading 116 days old. Safe, but confusing for a doctor.
2. **Old diagnoses still count.** One patient's injury from 105 days ago
   still counted as "fresh" (it didn't change the result: his BP alone sent
   him to the doctor). The same applies to pregnancy and surgery. Already
   on our known-issues list.

**What we'd like decided:**
1. Is 90 days the right default for readings? Should the doctor be able to
   choose a shorter window too (e.g. 30 days)?
2. Should "under control" use the same window as the plan limits?
3. How long should an injury, surgery or pregnancy count (e.g. injury and
   surgery 3 months, pregnancy 12 months)?

These are clinical choices and need a clinician's sign-off, like the rest of
our rules.

## Checks

- 209 automatic tests pass.
- Patients' plans were generated only in our own test database. Nothing was
  written anywhere else, and nothing reached a patient.

## Next

- Test the remaining 7 patients (asthma).
- Act on the window decision once it's made.
