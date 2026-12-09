# Work summary, 4 November 2026

## In short

Today we made the agent better at reading a patient's history:
- old lab results are no longer missed
- doctors can see every past visit
- a bug that showed the wrong visit as "latest" is fixed
- the app no longer depends on an old shared database

As always, **nothing reaches a patient until a doctor approves the plan**.

## 1. Old lab results are no longer missed

**Problem:** our safety rules only looked at readings from the last 90 days. A
patient with a **critical haemoglobin of 6 g/dL** from a report 150 days old
was not caught by the rule "haemoglobin below 8: no plan, a doctor decides".

**What we did:**
- **Lab results from reports now count for 6 months.** Blood tests are done
  much less often than BP or pulse, so 90 days was too short. Vitals stay at
  90 days.
- **The doctor can include older readings** when generating a plan: last 90
  days (default), last 6 months or last year.
- **Older readings can only make a plan stricter, never looser.** An old BP
  reading counts only if it is high. A normal old reading never replaces our
  cautious default for BP patients.
- The plan shows which readings were used and marks old ones, for example
  "Hb 6 g/dL (2026-06-06, older reading)".

**Result:** the patient with haemoglobin 6 is now sent to the doctor
automatically.

## 2. Bug fixed: the wrong visit was shown as "latest"

**Problem:** for some patients, the Patient Intelligence API lists visits
oldest first. We had assumed newest first, so:
- the screen showed the **older** visit's medicines and doctor's note as "latest"
- the AI could take an old visit for the current one
- for patients with more than 10 visits, we would have kept the **oldest** 10

**What we did:** visits are now always sorted by date, newest first, whatever
order the API sends.

**Result:** this didn't change any plan decision we saw. It did make the
screen and the AI's picture of the patient wrong.

## 3. Doctors can see every past visit

**Problem:** doctors' notes often hold important facts. For one patient, her
diabetes was written only in a note. The screen showed only the latest note.

**What we did:**
- **"Doctor's notes"** shows the notes from the latest 3 visits, with date and
  doctor.
- **A new "Visit history" picker** lists every visit by date. Picking one shows
  everything recorded at it: complaint, diagnosis, readings, lab results,
  medicines and the doctor's note.

**Cost:**
- **AI:** none. The history is for the doctor's screen only; the AI still reads
  the latest 10 visits, as before.
- **API:** no extra calls. The history comes from data already fetched when
  the patient is opened.
- **For reference:** the notes the AI does read are small, about 45 tokens for
  a patient with 2 visits. That's a tiny fraction of a cent per call.

## 4. Checked a real case: the agent now decides correctly

Yesterday one patient (65, high BP, "breathing problem while walking") got an
AI plan when she should have gone to a doctor. Re-checked today:
- the agent now says **"doctor must write the plan"** because of the
  breathlessness
- her readings and conditions are read correctly
- her notes now show in the right order

## 5. We no longer depend on the old reference database

**Problem:** at every start, the app also read an older shared database that
nobody maintains. It caused warnings and was one more thing that could fail.

**What we did:**
- Checked what it still gave us: only step-by-step instructions and pictures
  for 10 older exercises.
- Copied those into our own exercise file.
- Switched the old database off. It can be switched back on if ever needed.

**Result:**
- all 27 exercises have their steps in our own files
- patients see the same steps and pictures as before
- no more startup warnings

## Checks

- All 190 automatic tests pass, 7 of them new today: older readings, visit
  order, visit history.
- No AI was used for today's checks. Nothing was written outside our own test
  database.

## Questions for the meeting

1. **Clinical sign-off:** are 6 months right for lab results, and is the
   doctor's "include older readings" option acceptable? This is part of the
   wider clinician review of our rules, which are all still marked "not yet
   clinically reviewed". **When can that review happen?**
2. **Conditions written only in doctors' notes** (e.g. "DM not taking any
   treatment"): our rules don't read notes, because notes can also say "no
   DM". Doctors can now see every note on screen. Is that enough, or should
   we try reading notes?
3. **Next condition:** plantar fasciitis (heel pain) often sends patients to
   the doctor only because we don't cover it. Should we research it next, as
   we did for asthma?
4. **Data quality:** four patients have body temperatures of 34.4–34.9 °C,
   which look like data-entry errors. Who should we raise this with?
5. **Patient Intelligence API:**
   - Its web address changes every time it restarts, and it was down again
     today. Can it get a fixed address?
   - It gives the doctor's name only for a patient's last 10 visits. Can it
     include the doctor for older visits too?
6. **Exercise pictures** are links to a free public exercise library on
   GitHub. For production, should we host our own copies?
