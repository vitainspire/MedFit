# Proof of concept: what we have and what's missing

Written 2026-10-30, after the research for high BP, diabetes and asthma. Goal
of the proof of concept (POC): a doctor picks a real patient, chats with the
agent about them, clicks **Generate plan**, gets a safe draft that follows our
rules, edits and approves it, and the patient sees the plan on the Patient
tab. Then we test it on real patients for each condition.

## What we already have (works today)

| Part | What it does |
|---|---|
| **Doctor chat agent** | The doctor asks about one patient; the agent answers from the patient's record, with our rule-based conditions and the latest assessment. Conversations are saved and survive restarts |
| **Assessment** | Rules find the patient's conditions from the record; the AI can add conditions or raise severity, never lower them; the safety rules decide if a doctor must write the plan |
| **Plan draft** | Not severe: the AI picks 3–5 exercises from the allowed list, at doses set by the rules; if the AI fails or breaks a rule, the rules build the draft. Severe: "a doctor must write this plan" |
| **Safety rules** | 31 conditions, 27 exercises, 567 safety-grid entries; reading limits for BP, sugar, Hb, SpO2 and pulse; age 60+ and BMI 30+ limits; warning complaints (chest pain, breathlessness, wheeze…) |
| **Doctor screen** | Review queue, assessment with reasons and readings, edit exercises and doses with small warnings (never blocked), approve or reject, close a case |
| **Patient screen** | The approved plan only: each exercise with dose, rest and steps, large text for small phones |
| **Tests** | 154 automatic tests of the rules and drafts (no database, no AI); all pass |
| **Research** | `research/HYPERTENSION.md`, `research/DIABETES.md`, `research/ASTHMA.md` |

## What's missing

### 1. Blocker: the app can't read patients

**Built 2026-11-03:** `CLINIC_SOURCE=api` reads patients from the API
(`app/clinic_api.py`, `app/patient_api.py`, switch in `app/source.py`); the
database code is untouched for production. Adults only; the colleague's "not
suitable" shows as a warning on the draft (Option A); the chat sees her
summary. Tests: `tests/test_clinic_api.py`. Still to do: try it on the live
API (its URL must be current in `backend/.env`).

The app reads patients straight from the **clinic database, which is
suspended**. Every screen and the chat depend on it: the doctor list, the
patient list, the patient's record, the chat and **Generate plan** all fail
today.

What's needed: read patients from the colleague's **Patient Intelligence API**
instead (already tested, see `PATIENT_API_FINDINGS.md`):
- An API client, and the same five things the app reads today: doctors, a
  doctor's patients, one patient's record, age and sex for a list of
  patients, a doctor's name.
- Build the patient's record from three API calls (summary, timeline,
  snapshot), in the same shape the agent already uses, so the agent itself
  doesn't change.
- Read complaints and diagnoses from the timeline text (it has fixed labels);
  read readings from text such as "130/80 mmHg", "96%", "88 bpm".
- **Adults only:** the API's lists include children (we saw a 4-year-old);
  the app must leave out under-18s itself.
- The API address and key go in `backend/.env` (they change when the API
  restarts).
- Keep the clinic-database code for when it comes back, with a switch between
  the two.

### 2. Data the API gives differently

| Item | Today (clinic DB) | From the API | What to do |
|---|---|---|---|
| BP and sugar "under control" | The clinic's vital flags with HIGH / CRITICAL | Flags exist but use other words (e.g. `ABNORMAL`, `ELEVATED`) | Map them, or decide control from the readings themselves |
| Sugar and Hb readings | In the vitals | Rare (6 of 18 diabetics had sugar) | Most diabetics will have no sugar rule; accept for the POC |
| Complaint duration, follow-ups, open episodes, care tasks | Read | Not available or only in text | Not needed for plans; the chat will have less context |
| Emergency and referral flags | Read | Available per visit | Map them |
| The colleague's flags ("Asthma / COPD not settling", "Critical lab values") | Not available | Available | Use as extra "send to a doctor" signals |
| The colleague's "can exercise" result | Not available | Available | Use it: her "No" stops a draft |

### 3. The chat agent

- The chat sees our quick rule matches only. For BP, diabetes and asthma it
  shows the raw "to be decided" markers (`bp_any`, `diabetes_any`,
  `asthma_any`) instead of "under control" or "not under control", until the
  doctor clicks Generate plan. The chat should get the decided result.
- The chat's instructions don't mention the reading limits or asthma; it
  answers from the record and the latest assessment only. Fine for the POC,
  but worth a line.
- The two copies of each chat turn can drift apart, and memory grows forever
  (`KNOWN_ISSUES.md` #3, #4). Not a blocker for the POC.

### 4. The plan itself

- **Condition advice doesn't reach the patient.** Advice such as "always warm
  up, stop if wheezy" (asthma), "eat before exercise, check your feet"
  (diabetes) or "don't hold your breath" (BP) only appears when it is attached
  to one exercise. There is no place for advice that belongs to the whole
  condition. Needed: the plan shows each condition's advice to the patient.
- **No weekly plan.** All three research docs propose how often (days a
  week), how long (minutes) and how hard (talk test). Plans today are only
  sets × repetitions or minutes. Tracker step 5; the biggest change, can come
  after the first POC.
- **Drafts vary little:** every draft started with Walking in the last dry run
  (`KNOWN_ISSUES.md` #10). Recheck after the new rankings.
- **English only;** most patients prefer Hindi (`KNOWN_ISSUES.md` #8). A
  decision for later.

### 5. Testing

- **Load the new rules:** the asthma data reaches the temp database only when
  the backend restarts.
- **A test list of real patients from the API**, replacing
  `MANUAL_TESTING.md` (its patients came from the clinic database): for each
  condition, patients who should get a draft and patients who should go to a
  doctor. We already know the 13 asthma and COPD patients.
- **The dry run** (`scripts/dry_run.py`, many patients at once) also reads the
  clinic database: it needs the API too.
- **No end-to-end test:** today's tests check the rules on their own. Needed:
  a check that runs the whole flow (record → assessment → draft) on a few saved
  patient records, without calling the API or the AI.
- **What to check on each test patient:** the conditions found, controlled or
  not, the severity and its reasons, the exercises in the draft, the warnings
  the doctor sees, and the plan the patient sees.

### 6. Safety and access (before anyone outside the team uses it)

- The backend doesn't check that the doctor is really the patient's doctor
  (`KNOWN_ISSUES.md` #2). No login.
- "Knee joint pain" wrongly makes a patient severe (`KNOWN_ISSUES.md` #1).
- Old pregnancies still count (`KNOWN_ISSUES.md` #5).
- The testbed's top bar is cut off on small phones (`KNOWN_ISSUES.md` #11).
- Nothing is clinically reviewed yet: the safety grid, reading limits,
  aliases and warning complaints all need a clinician's sign-off.

## Suggested order

1. **Read patients from the API** (blocker; section 1), with the adults-only
   filter and the colleague's "can exercise" result.
2. **Restart and load the rules;** check the doctor list, a patient's record,
   the chat and Generate plan on one patient.
3. **The chat gets the decided conditions** (section 3).
4. **Condition advice on the plan** (section 4).
5. **Test list and dry run on real patients** for BP, diabetes and asthma
   (section 5); record what each patient got.
6. **End-to-end check** on saved records.
7. Later: the weekly plan, Hindi, login and the doctor check, clinical review.

## Open questions

1. For the POC, should the colleague's "can exercise: No" stop a draft
   completely, or only show as a warning to the doctor?
2. Which doctors and how many patients per condition should the POC be tried
   on?
3. Is the API kept running while we test (it stops when its machine is off,
   and its address changes on restart)?
4. Does the POC need the weekly plan, or is the exercise list enough for a
   first demonstration?
