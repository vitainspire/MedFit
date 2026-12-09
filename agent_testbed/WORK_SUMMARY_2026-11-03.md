# Work summary, 3 November 2026: live patient data, testing, safety fixes

## In short

Today we connected the exercise agent to live patient records through the
Patient Intelligence API, made the app easier to test, and tested it on 28
real patients with diabetes, high blood pressure or asthma. The test found two
gaps in the safety rules, and both are now fixed. One patient who should have
gone to a doctor got an AI plan instead; she now goes to the doctor.

As always, **nothing reaches a patient until a doctor approves the plan**, and
all the rules are marked "not yet clinically reviewed".

## 1. Live patient records through the Patient Intelligence API

The clinic database is suspended, so the app now reads patient records from
the Patient Intelligence API instead.

- **A single switch** in the settings chooses where records come from: the
  API (now) or the clinic database (for production). Nothing was removed, so
  going back to the database later is a one-line change.
- The screens, rules and AI work the same either way.
- The API's **"can this patient exercise?" check** is shown to the doctor:
  - "Not suitable" adds a warning line at the top of the draft.
  - It never blocks the draft. The doctor decides (agreed today).
- **Cost control:**
  - Listing a doctor's patients now takes one request, not one per patient.
    This fixes a slowdown and needless load on the API.
  - Patients' age and sex are remembered for a day.
  - None of today's checks used the AI. They only read records, at no cost.

## 2. More of the patient record reaches the doctor and the agent

Comparing the app with the raw records showed some information was being lost.
Now:

- **Lab results from uploaded reports** (haemoglobin, sugar, thyroid and so
  on) are shown with their status, for example "Haemoglobin 6 g/dL, Critical
  (Low)". Haemoglobin and sugar also feed our safety rules.
- **Doctors' notes written over several lines** are kept whole. Before, only
  the first line was kept.
- **Clinical flags** (for example "critical lab values", "persistent
  bleeding") are shown on the patient's page.

## 3. Easier testing: find a patient by ID

A tester can now paste a patient ID. The patient opens, and the doctor who saw
them most is picked automatically. The doctor list shows that patient's
doctors first. Before, you had to find the right doctor first.

## 4. Test on 28 real patients

We ran our rules, without the AI, on 30 patient IDs: 10 asthma, 10 diabetes
and 10 high blood pressure, 28 different people.

| Result | Patients |
|---|---|
| AI drafts a plan for the doctor to review | 7 (after today's fix: 6) |
| Sent to a doctor to write the plan | 21 (after today's fix: 22) |

Main reasons a patient goes to the doctor:

| Reason | Patients |
|---|---|
| Warning signs in a complaint (chest pain, breathlessness, dizziness, tingling) | 11 |
| A condition we don't cover yet (e.g. plantar fasciitis) | 7 |
| Blood pressure not under control | 6 |
| Asthma not under control | 3 |
| Heart or nerve problem, COPD, fresh injury | 6 |

Many patients have more than one reason.

## 5. What the test found, and what we fixed

We reviewed one AI-drafted plan in detail (a 65-year-old woman with high blood
pressure).

**Correct:**
- The safety rules allowed only safe exercises for her blood pressure.
- The doses were lowered one step for her age.
- The AI picked only from the allowed list.

**Fixed today:**

1. **A warning sign was missed.** Her record says "breathing problem while
   walking". Breathlessness on effort in an older patient with high blood
   pressure should go to a doctor. Our warning list knew "breathlessness" and
   "shortness of breath" but not everyday wordings. We added 10:
   - breathing problem, problem in breathing
   - breathing trouble, trouble breathing
   - breathing issue
   - difficulty breathing, short of breath
   - SOB (doctors' shorthand)

   These apply to every patient, whatever the condition. She now goes to the
   doctor.
2. **Walking was missing from the plan.** Our research for high blood
   pressure, diabetes and asthma all says walking is the core exercise, but
   the AI wasn't told this and left it out. Now every draft starts with
   walking, or marching on the spot when walking isn't allowed. The AI picks
   the other exercises.

## 6. Open points for decision

1. **Old lab results.** Our rules only use readings from the last 90 days.
   One patient has a critical haemoglobin of 6 g/dL from 150 days ago, so the
   "no plan below 8" rule doesn't apply to her. The doctor still sees the
   value.
   - **Proposal:** keep critical lab results valid for 6 months.
2. **Suspicious temperature readings.** Four patients have body temperatures
   of 34.4–34.9 °C, a hypothermia level and very unlikely in a clinic visit.
   These send them to the doctor. It looks like a data-entry problem
   (Fahrenheit values stored wrongly) to raise with the data team.
3. **Conditions written only in doctors' notes.** One patient's diabetes
   appears only in the doctor's instructions ("DM not taking any treatment"),
   which our rules don't read. Reading notes is risky (notes can say "no DM"),
   so for now we rely on the doctor seeing it.
4. **More conditions.** Plantar fasciitis (heel pain) is common in our
   patients and has well-known exercises. Researching it the way we did for
   asthma would let these patients get a draft instead of going to the doctor.
5. **Wording of the AI's reasons.** In one draft, the AI said an exercise
   "helps manage breathing problems". That's a health claim it's told not to
   make. A tighter instruction would fix it.
6. **The API's web address changes** whenever it restarts. A fixed address on
   the API side would avoid updating our settings each time.

## Checks

- All 183 automatic tests pass, 8 of them new today: lab results, multi-line
  notes, the new warning words, walking-first plans and finding a patient's
  doctors with a single request.
- No AI was used for any of today's checks, and nothing was written outside
  our own test database.
