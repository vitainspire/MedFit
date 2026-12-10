# Data flow: where the agent's data comes from

How a patient's clinic record becomes a list of our condition codes, and
from there a decision on whether the AI may draft an exercise plan or a doctor must write it.

Last checked against the code and the databases: 2026-10-24.

## The four sources

| Source | Env var | Access | What we take | Read when |
|---|---|---|---|---|
| Clinic DB (live clinic Supabase) | `CLINIC_DATABASE_URL` | **Read-only** (every transaction is READ ONLY) | The patient's record | Every assessment and every doctor-chat turn |
| Reference DB (a colleague's Supabase), **off since 2026-11-04** | `REFERENCE_DATABASE_URL` | **Read-only**. We may not create tables there. | Conditions, safety grid, exercises with instructions and images | **Once, at startup** |
| Our CSV files (`backend/data/`) | — | In the repo | Our conditions and safety grid (a superset of the reference DB's), the alias file, the warning complaints | **Once, at startup** |
| Temp DB (ours) | `TEMP_DATABASE_URL` | Read and write, schema `agent_tmp` | The merged reference data, plus everything the agent produces | Always |

At runtime the agent **never reads the reference DB or the CSVs directly**. It reads the merged copy in the temp DB.

```
startup:      Reference DB ─┐
                            ├─ merge (store/seed.py) ─→ Temp DB reference tables
              data/*.csv ───┘

per patient:  Clinic DB ─→ patient record ─→ aliases (rules) ─→ AI ─→ safety rules ─→ assessment
                           (app/clinic.py)   (agent/conditions.py)  (agent/assess.py) (agent/routing.py)  (Temp DB)

                                                                                       │
                           severe ─→ "doctor must write the plan" (no AI) ←────────────┤
                           not severe ─→ AI picks from allowed exercises ─→ rule check ─→ draft (Temp DB)
                                         (agent/draft.py)                (store/plans.py)
```

## 1. Startup: building the reference data

`store/seed.py` runs on every start. It drops and rebuilds these temp DB tables, so the reference DB and CSV edits flow in on the next restart:

| Temp DB table | Built from | Rows (2026-10-23) |
|---|---|---|
| `conditions` | `data/conditions.csv` + reference `conditions` | 38 since 2026-11-30 (`diabetes_complication`, refer: foot ulcer, gangrene, retinopathy; fix 16 item 8); 37 (25 supported, 12 refer); since 2026-11-20 `skin_condition` is split into `skin_fungal` (tinea) and `skin_dermatitis` (dermatitis, eczema, psoriasis), each with its own advice (fix 01); `hypothyroid` (supported) and `hyperthyroid` (refer) added 2026-11-18; asthma codes added 2026-10-30; `hand_pain`, `skin_condition` (supported) and `skin_infection` (refer) added 2026-11-17 |
| `safety_rules` | `data/safety_grid.csv` + reference `safety_grid` | 825 since 2026-11-20 (the 33 skin rows copied to both skin codes); 792 since 2026-11-18 (33 for `hypothyroid`); 759 since 2026-11-17 (192 for the 6 exercises and 2 conditions added that day); before that 567 (463 safe, 101 modify, 3 avoid); 100 of them for the 5 exercises added 2026-10-28, 160 for the 8 added 2026-10-29, 40 for the 2 breathing exercises and 27 for `asthma_controlled` added 2026-10-30 |
| `exercises` | `data/activity_taxonomy.csv` | 33, all with steps (6 added 2026-11-17: 4 hand exercises, Wall Pelvic Tilt, Mini Squat); 10 with pictures (the older exercises' steps and picture links were copied from the reference DB on 2026-11-04). Walking is in minutes since 2026-10-29 |
| `condition_aliases` | `data/condition_aliases.csv` only | 2026-11-30: 11 rows for diabetes complications (foot ulcer, diabetic foot, gangrene, retinopathy, NPDR, PDR → `diabetes_complication`; DPN, burning feet → `neurological`; bare "DR" left out); 211 (2026-11-20: `acd` and `dermatophytosis` added with the skin split); 209 (2026-11-18: thyroid wording; `thyroid_any` means "type not recorded", decided by the rules like `bp_any`); 191 on 2026-11-17 (a row may name several codes, `a|b`, loaded as one alias per code) |
| `reading_rules` | `data/reading_rules.csv` only | 15 (bands for BP, sugar, Hb, SpO2, resting pulse: what a reading rules out, by exercise property) |
| `warning_complaints` | `data/warning_complaints.csv` only | 41 (back-pain red flags added 2026-11-17) |

**Merge rules** (`store/seed.py`, reading via `store/reference.py`):
- A condition, rule or exercise found in either source is kept.
- If both have a rule or a condition bucket, the **stricter one wins** (avoid > modify > safe; refer > supported). Every disagreement is logged at startup. On 2026-10-23 there were none: the reference DB's 17 conditions and 132 rules all match our CSV.
- Doses, **instructions** (`instructions` column) and **images** (`images` column, picture links) all come from our CSV, each list separated by `|`. The picture links point to a free public exercise library on GitHub (free-exercise-db).
- **Since 2026-11-04 the reference DB is off** (`REFERENCE_DATABASE_URL` left empty): our CSVs hold everything it gave us. If it is set again, it is merged in as described here, and its steps and images win where it has them.

**What we don't use from the reference DB:**
- `demo_gif`: paths inside the colleague's app (`/static/demos/...`), which we can't load.
- `video_catalog`: every URL is empty.
- `rag_chunks`: 834 chunks of medical reference text. Not used yet.
- `users`, the token tables, `user_program`, `activity_logs` and similar: all empty, and they belong to a separate fitness app.

## 2. What we read from the clinic DB

All queries are in `app/clinic.py` (`patient_context()`). They are fixed SQL: the AI never writes queries. Patient names, phone numbers, addresses, government IDs and uploaded documents are **never selected**.

Scope: the patient's last **10 completed visits** (API source since 2026-11-20, fix 10: the last 10 visit **dates**, the records of one date joined into one visit; complaints of older records within 6 months go to the AI as `older_complaints`). Vital flags come from the last **5** visits, leaving out readings flagged IMPLAUSIBLE.

### Structured columns (fixed values)

| Table.column | What it holds | How it's matched |
|---|---|---|
| `patient_condition` → `long_term_condition.name` | Conditions a doctor formally recorded, from a fixed list of 21 names ("Hypertension", "Diabetes Mellitus"…). Only ~659 records exist. | Exact name, alias source `long_term_condition` |
| `patient.long_term_conditions` | The patient's own condition list (JSON), with the same 21 names | Exact name, alias source `long_term_condition` |
| `patient.health_history_json` | Registration questionnaire: `hypertension`, `diabetes`, `thyroid`, `heart_disease`, `asthma`, `high_cholesterol`, `tuberculosis` marked present | Exact key, alias source `health_history` |

These cover general medical conditions only, not knee, back or neck problems.

### Free text (typed by doctors and staff)

| Table.column | What it holds | How it's matched |
|---|---|---|
| `prescription.provisional_diagnosis` / `confirmed_diagnosis` | The diagnosis, e.g. "DJD knee spine", "htn, t2dm". ~10,400 different wordings. | Alias phrases (source `text`), then the AI. From all 10 visits. |
| `visit.chief_complaint` | Why the patient came, e.g. "knee pain". ~41,700 different wordings; 13,886 visits have a complaint but no diagnosis. | Alias phrases, then the AI. **Only visits in the last 6 months** (`RECENT_DAYS`). Also checked for warning complaints. |
| `prescriptionitem.medication_name` | Medicines on each prescription | The AI only (e.g. Metformin → diabetes) |

**Knee, back, neck and injury conditions come almost entirely from free text.**

### Used for the decision, not to find conditions

| Table.column | Use |
|---|---|
| `visit_vital_flag.code` / `severity` | The clinic's own flags (`BP_SYS_HIGH`, `SUGAR_MG_DL_CRITICAL`…): whether BP or sugar is under control, and critical readings |
| `visit.vitals_json` | Readings: BP, sugar, weight, height (BMI ≥ 30 → `obesity`) |
| `prescription.is_emergency` | An emergency visit sends the patient to the doctor |

Also read, for the doctor chat and the side panel: complaint duration, instructions to the patient, follow-up dates, referrals, open episodes and care tasks.

## 3. The alias file: clinic wording → our codes

`backend/data/condition_aliases.csv` is the bridge. The clinic DB has no condition codes, while the reference data uses them everywhere. Columns: `source, phrase, code, note`.

| source | Matches against | Rule | Example |
|---|---|---|---|
| `long_term_condition` | Clinic condition names | Exact name, ignoring case | `Hypertension → bp_any` |
| `health_history` | Questionnaire keys | Exact key | `thyroid → other_unlisted` |
| `text` | Diagnoses and complaints | The phrase appears as **whole words, in order** | `oa knee → arthritis_knee` matches "bilateral oa knee" but `knee pain` won't match "kneepain". **Longest match wins** (2026-11-17): a phrase found inside a longer alias at the same place is dropped, so "knee joint pain" is knee pain only, "pre diabetes" prediabetes only |

- **Special codes:** `bp_any` and `diabetes_any` aren't condition codes. They mean "BP / diabetes present, control to be decided", and the safety rules turn them into `bp_controlled` / `high_bp` or `diabetes_controlled` / `diabetes`.
- **Checked at startup:** an alias pointing at an unknown code is dropped with a warning.
- **Unmapped means flagged, not dropped:** a clinic condition or questionnaire item with no alias is reported as "unmapped" and becomes `other_unlisted`, so a doctor decides.
- **Complaint-only:** a code found only from a complaint (a symptom, not a diagnosis) is marked `complaint_only`, so the doctor sees it's a best match.
- **Problems we have no exercises for:** shoulder, foot, heel, general joint pain (`joint pain`, bare `arthritis`, `djd`) and similar map to `other_unlisted`, so a doctor writes the plan. Hand pain (`hand_pain`) and skin problems have their own codes since 2026-11-17 (`skin_fungal` and `skin_dermatitis` since 2026-11-20), thyroid (`hypothyroid`, `hyperthyroid`) since 2026-11-18: a bare "thyroid" is treated as underactive unless the latest resting pulse is 90/min or above (`agent/routing.py` → `_resolve_thyroid`).

`backend/data/warning_complaints.csv` lists complaint phrases such as chest pain, breathlessness, dizziness, fainting, palpitations, numbness and seizure. One in a complaint from the last 6 months sends the patient to a doctor, whatever their condition. Breathlessness has everyday wordings too (breathing problem, short of breath, SOB…). Since 2026-11-20 (fix 10) a row can have `stops` = no: shown to the doctor as a concern only (leg or muscle pain: "ask: pain on walking?").

**Both files are provisional and need clinical review**, like the safety grid. To support new wording, add a row and restart the backend.

## 4. The assessment, step by step

`POST /patients/{id}/assess` → `agent/draft.py` → `generate_plan()`, which runs `agent/assess.py` → `run_assessment()` and then drafts the plan (section 4a).

| Step | Code | AI? | What happens |
|---|---|---|---|
| 1. Load the record | `app/clinic.py` | No | Section 2 |
| 2. Rules | `agent/conditions.py` → `rule_findings()` | No | Alias matching, warning complaints, BMI, unmapped list |
| 3. AI | `agent/assess.py` → `_ask_ai()` | **Yes** | Reads the record, picks codes from the 28 and quotes the record for each, and writes a one-line problem, body area, severity, concerns and missing information |
| 4. Checks | `agent/assess.py` → `_check()` | No | Drops an AI code outside the list, and an AI quote not found word for word in the record. AI `other_unlisted` becomes a concern, not a condition. An AI "not under control" for BP or sugar stands only if the quote itself says so ("uncontrolled DM"); otherwise the flags decide. |
| 5. Safety rules | `agent/routing.py` → `finalize()` | No | Merges the findings and decides severity (below) |
| 6. Save | `store/assessments.py` | No | `assessments` table: codes, evidence, severity, reasons, the AI's raw answer, dropped findings, model |

**Severe** (a doctor writes the plan, with no AI draft) if any of these is true:
- any final code has bucket `refer` in the `conditions` table (heart, pregnancy, recent surgery, acute injury, neurological, `high_bp`, `diabetes`, `other_unlisted`)
- BP not under control (since 2026-11-20, fix 03): the **average of the readings on the latest 3 dates within 90 days is 160/100 or above**, or any BP reading in the last 5 visits is CRITICAL. An average of 140–159/90–99 is "BP above target": an AI draft with the 140/90 reading limits. One reading only: "BP, control not known". Sugar not under control: the **latest reading is flagged HIGH or CRITICAL**, or **any reading in the last 5 visits is CRITICAL** (ELEVATED and LOW don't count)
- a critical vital flag, or an emergency visit, in the recent visits
- a condition a doctor recorded as `SEVERE` in the clinic (`patient_condition.severity`)
- a warning complaint in the last 6 months (dizziness only at age 60+ or with BP, diabetes or a heart condition; otherwise it's a concern for the doctor, decided 2026-11-05; blurred vision only with diabetes, otherwise a concern, since 2026-11-30, fix 16 item 9)
- the AI rated the case severe **with a reason quoted from a visit's diagnosis** (since 2026-12-01, the "middle way"; checked in `diagnosis_provisional` / `diagnosis_confirmed` themselves, not taken from the AI's own "where"): "AI rated it severe from a diagnosis: …". An AI "severe" from anything else (a complaint, or no reason) is **not a stop**: it becomes the warning "AI suggests a doctor writes this plan: <problem> (<quote>, <where>)", first among the concerns and first in "Why this draft" (in bold on screen), and counts as moderate. Why: 6959e408 was moderate 3 times and severe once on the same record, on the complaint word "weakness"; the AI's real catches (pancytopenia, cirrhosis, dry run October) were diagnoses. Complaints that matter stop by rule (warning complaints). The same day, serious illnesses the AI used to catch alone were added as aliases → `other_unlisted` (cirrhosis, liver disease, jaundice, hepatitis, pancytopenia, carcinoma, cancer, malignancy, tumour, metastasis, dialysis, renal / kidney failure, ESRD, tuberculosis, Koch's)
- the AI failed **and** the rules found nothing

The AI can add conditions and raise severity, but never remove a condition or lower severity; since 2026-12-01 its "severe" stops the draft only from a diagnosis (above), otherwise it is a warning. A refer condition the AI adds still makes the case severe through the rules. If the AI call fails, the rules' result is used alone.

## 4a. The plan draft

Right after the assessment, `agent/draft.py` → `build_draft()` turns it into a draft in `plan_proposals`, linked by `assessment_id`. Nothing reaches the patient until a doctor approves it.

| Case | `source` | What the draft holds |
|---|---|---|
| Severe, or any `refer` condition | `doctor` | No exercises and no AI call: "A doctor must write this plan", with the severe reasons |
| Not severe, AI answer passes the checks | `ai` | A balanced plan (since 2026-11-16): walking first, then one exercise per slot (leg strength, upper-body strength, balance, breathing last), the AI's choice among each slot's best 3, at the rules' doses; a line per exercise for the doctor (shown under the exercise, field `why`, since 2026-11-17, plan C: the AI writes it, using our research lines from `data/exercise_benefits.csv` as its only health facts; a line with a number not in that evidence or the patient's age/BMI is dropped for our research line, else a rules line) and a short reason ("Why this draft"); the patient's instructions: since 2026-11-20 (fix 02) the AI writes only 1–2 opening sentences (it reads the doctor's latest note and must not contradict it); code adds the effort line, each condition's fixed advice (`patient_advice` in `data/conditions.csv`) and the warning signs (`agent/draft.py` → `patient_instructions()`) |
| Not severe, AI failed or broke a rule | `rules` | The same balanced plan with each slot's best fit (`starter_exercises()`), and why the AI draft was dropped |

**The main condition** (fix 19, 2026-12-03, `store/main_condition.py`): from the record's Conditions section, the conditions a doctor recorded, else those in the health history (all of them if several), else none; a doctor can change it (`POST /patients/{id}/main`). Every exercise's why starts with it: the AI's part checked against our research line, else that research line, else "<label>: safe for it, but not aimed at it" (an AI part for it with no research line is dropped). "Why this draft" names it after "This draft is for", and its point comes first. It changes no exercise or dose.

**The balance place follows the patient** (fix 20, 2026-12-03, `store/plans.py` `plan_shape()`): balance stays at 60+, BMI under 18.5 or with no main condition; otherwise that place goes to a strength, mobility or stretch exercise our research links to the main condition, not already offered (P1: Side Leg Raise or Mini Squat). Nothing fits: balance stays. "Why this draft" says so after the main condition line.
Fix 22 (2026-12-03): for asthma as the main condition that place takes a second breathing exercise (Pursed-lip Breathing; never the breathing slot's own best); a balance exercise kept for age (60+) gives the age reason as its why.

**Only research-backed why parts** (fix 21, 2026-12-03): for every condition, an AI part is kept only when `data/exercise_benefits.csv` has a line for that condition and that exercise (obesity lines added from `research/OBESITY.md`); an exercise with no part left shows its slot's plain line ("Balance: trains steadiness on the feet.").

**What the AI is allowed:** `store/plans.py` → `candidates()` lists the exercises the safety grid allows for **every** condition (none for a `refer` condition, none marked `avoid` for any condition, and at age 60+ or BMI 30+ nothing high impact or on the floor, read from the exercise's `impact` and `position`), at the grid's starting dose (one step lower at 60+). `plan_slots()` then makes the plan's slots from that list by exercise type (and `body_part` for strength), each with its best 3 by usefulness rank ("safe" or "modify" alike; holding exercises never). An empty slot is left out and the plan is filled up to 5 with the next best other exercises. The AI only picks one option per slot; a pick that is no option, or two in one slot, drops the AI draft. It never sets doses or the order.

**Checked before saving:** `violations()` rejects an unknown exercise or condition, a missing rule or `avoid` for any condition, a `refer` condition, more than 5 exercises, a duplicate, and sets or amounts outside 1..`max_sets` / `max_amount`. An AI draft that fails falls back to the rules; a rules draft that failed would become a doctor item (it can't happen with a consistent grid).

**Replacing:** a new draft supersedes the pending one. For a patient with an approved plan the draft is an `update`, with `changes` (added, removed, dose changed). Once approved it is the plan the patient sees; older plans stay as history.

**What it costs:** one more AI call, only when not severe: the allowed list plus the age, sex, BMI, problem, body area, conditions and concerns (~600 tokens in, ~400 out). The full record isn't sent again.

## 5. What the AI sees, and what it costs

Each assessment sends:
1. **Fixed instructions + the 28 conditions** (~1,320 tokens, the same for every patient)
2. **What the rules already found**
3. **The record as JSON** (`_record()`): age and sex, BMI, recorded conditions, condition list, health history, other history, the last 10 visits (complaint, diagnosis, medicines, vitals, instructions, follow-up), vital flags, alerts. Medicines only from visits in the last 90 days (`medicine` row of `data/time_windows.csv`, since 2026-11-16); the latest prescription (for the medicine notes) only with the medicines still being taken, i.e. prescription date + duration not yet passed (since 2026-11-20, fix 04): the AI may note how a current medicine affects exercise (e.g. sugar tablets: low sugar during exercise) as a concern, never suggest a change. No rule uses medicines.
4. **CLINIC_FLAGS** (API source only, since 2026-11-16): the colleague's high and medium clinical flags, one line each with when they were seen ("current", "past, last seen <date>" or "undated"), sent apart from the record. Left out in code: medicine flags, and "past" flags older than the `clinic_flag` row of `data/time_windows.csv` (183 days). The same flags are shown to the doctor among the concerns as "Clinic flag: …" lines written by our code (with their dates; also when the AI fails). The AI reads them for context only, and writes one `medicine_notes` item per medicine on the latest prescription (within 90 days) that changes exercise, shown as "Medicine: …". A quote from the flags is never accepted as evidence for a condition. About 300–600 tokens more per assessment (bd8b445c: 8 of 14 flags sent).

Measured on 20 real patients (about 4 characters per token):

| Part | Avg tokens | Max |
|---|---|---|
| Fixed instructions + condition list | ~1,320 | ~1,320 |
| Medicines (repeated in every visit) | ~270 | ~700 |
| Other visit fields | ~150 | ~440 |
| Rest of the record | ~190 | ~370 |
| Vitals | ~90 | ~300 |
| Complaints + diagnoses (free text) | ~45 | ~130 |
| **Total input** | **~2,060** | **~3,000** |

Output is roughly 300–500 tokens. Model: `LLM_MODEL` in `backend/.env` (`provider:model`, built with LangChain's `init_chat_model`, since 2026-11-18, set to Claude; before that gpt-4o-mini via OpenRouter, which the token figures above were measured with). The alias matching, warnings and safety rules use **no tokens**.

Nothing is cached: every click runs the AI on the whole record again. Proposed savings, not yet built:
- Reuse the last assessment when the record hasn't changed.
- Put the variable parts (date, rule findings) after the fixed instructions, so OpenAI's automatic 50% prompt-caching discount applies.
- List each medicine once instead of in every visit, and drop vitals, patient instructions and doctor names from the AI's copy.

## 6. The doctor chat

`POST /chat` → `agent/main.py` → graph `load_context → agent ⇄ tools` (fix 18, since 2026-12-02: the AI looks things up instead of reading the whole record).

- `load_context` (`agent/nodes.py`, no AI): reads the same clinic record and adds the latest saved assessment, the approved plan, the pending draft (in full, with "Why this draft" and the ask list) and any open case. `programme()` builds `CONDITIONS`: the conditions **as decided** ("BP under control", not the raw `bp_any`), from the latest assessment, else from the rules alone (`routing.finalize()` without the AI), with whether a doctor must write the plan. Conditions a doctor crossed out are marked CROSSED OUT.
- `agent` (the AI): the doctor-chat prompt (`DOCTOR_CHAT` in `agent/prompts.py`) + `CONDITIONS` + `STATUS` + a short `PATIENT` core (`core_block()`: age, sex, BMI, vital flags, medicines, alerts, history; no visits). It either answers or asks for tools. At most 5 tool calls a question (`MAX_TOOL_CALLS`); then it must answer with what it has.
- `tools` (`agent/tools.py`, read-only, no AI): `get_visits` (by dates or the last N), `get_readings` (BP, sugar, HbA1c, Hb, SpO2, pulse, TSH, weight, height), `check_exercise` (one exercise against our safety rules), `list_programme` (the exercises the rules allow, by type), `get_draft`, `get_plan`, `get_research` (our research lines). The patient always comes from the server, never from the AI. The answer ends with a "Looked up: …" line naming what was used.
- **What the AI remembers:** the last 6 questions of this chat (`HISTORY_TURNS`), each exactly as it happened, with its tool calls and their full results, then the current question.
- **Rules in the prompt:** our exercises first ("In our programme:"); then, optionally, a few ideas from general knowledge, each marked **[No equipment]** and labelled "not in our programme, so they can't go into a plan yet". No web search. It never judges BP, sugar or asthma control from readings. Plain text (Markdown is stripped).
- **Chats (fix 18a, 2026-12-07):** a doctor keeps the same chat until they press **New chat**, which starts an empty one (the AI remembers nothing of the old one). Older chats stay listed (`GET /chats`) and can be opened again. Nothing is deleted. A chat is its `thread_id`; the first chat of a doctor and patient keeps the old ID `doctor:{doctor_id}:{patient_id}`.
- **Saving:** each turn is kept twice: LangGraph's checkpointer (`checkpoint*` tables, what the AI remembers, with every tool result) and `messages` (the question, the answer and the "Looked up" list: what the screen shows). `messages` is written after the AI answers, retried 3 times; if every try fails the doctor still gets the answer, with a note that it won't show after a reload (bug #3, 2026-12-08).
- **Memory size:** LangGraph saves a full copy of the chat after every step; only the latest is read. `prune_memory()` keeps the latest copy of each chat and deletes the older ones, after every question and for every chat on start (bug #4, 2026-12-08). The AI remembers the same; `messages` isn't touched.

## 6a. The patient's week, progress and reported problems (2026-12-09, 2026-12-10)

- **Weekly timetable** (`store/schedule.py`): the plan's week starts on the day it was approved (Day 1; Day 8 starts week 2), so each exercise keeps the same weekdays. Built by code from each exercise's days a week (`days_per_week`), never by the AI: every-day exercises on all 7 days; a strength or holding exercise (up to 3 days a week) never on two days in a row, Day 7 to the next Day 1 included; everything else spread with its rest days apart; within that, every combination is tried and the most even week wins. Not stored: worked out again each time, so a doctor's edit rebuilds it from the same Day 1. POC rules, not clinically reviewed.
- **Progress** (`store/progress.py`, table `exercise_log`): one row per plan, exercise and day. Counted per plan-week against the timetable; a tick on a day that wasn't planned counts ("extra"), up to the planned days. A missed day is missed; the last 7 days can still be marked. The day is the patient's phone date (one day either side of the server's).
- **Reported problems** (`exercise_issues`): the patient's note on one exercise. At once, by rules: warning signs (`data/warning_complaints.csv`) → the patient sees a fixed "stop and contact your doctor" message. In the background, `agent/issue_advice.py`: a warning sign → no exercise suggested; a body problem in the note (`data/condition_aliases.csv`, plus body word next to a pain word: knee, back, hip, hand, neck; shoulder, ankle, foot → doctor decides) is added to the patient's conditions for this suggestion only; then one AI call picks easier dose / replace / pause / keep among the exercises `candidates()` allows that aren't in the plan; code checks it (else the rules' own suggestion). The AI sees the conditions (from the latest assessment, crossed-out ones left out), the plan, the note and the options with their research lines; no record. Age, BMI and readings come from the latest assessment (`assessments.bmi` saved since 2026-12-10). The doctor applies it in the plan editor; nothing changes for the patient until they save.

## 7. What's stored in the temp DB

| Table | Holds | Lifetime |
|---|---|---|
| `conditions`, `safety_rules`, `exercises`, `condition_aliases`, `warning_complaints` | Reference data (section 1) | Rebuilt on every start |
| `assessments` | Every assessment run, with evidence and the AI's raw answer | Kept |
| `messages` | Every doctor-chat turn: question, answer, "Looked up" list (what the screen shows) | Kept |
| `chat_threads` | One row per chat a doctor started (fix 18a): doctor, patient, `thread_id`, title (the first question), started and last used | Kept |
| `checkpoints`, `checkpoint_blobs`, `checkpoint_writes`, `checkpoint_migrations` | LangGraph's conversation memory, with every tool result | Latest copy of each chat only (bug #4) |
| `plan_proposals` | Plan drafts waiting for a doctor (`source` ai, rules or doctor), linked to their assessment | Kept |
| `plans` | Doctor-approved plans: what the patient sees | Kept |
| `cases` | Concerns passed to a doctor (from the old patient chat) | Kept |
| `main_conditions` | The main condition(s) a doctor chose for a patient, or `[]` (back to the record's), one row per action; the draft saves what it used in `plan_proposals.main_condition` (fix 19, 2026-12-03) | Kept |
| `exercise_log` | The patient's ticks: plan, exercise, day, done (2026-12-09) | Kept |
| `exercise_issues` | Problems the patient reported: plan, exercise, day, note, resolved; since 2026-12-10 `warning` (signs found), `suggestion` and `suggestion_status` (pending, done, failed) | Kept |
| `plan_edits` | Every in-place edit of a current plan: before, after, changes, the typed name (2026-12-09) | Kept |
| `crossed_conditions` | Conditions a doctor crossed out (no longer active) or uncrossed, one row per action, by a doctor or 'auto' (recorded again by a later visit); a crossed-out condition doesn't count for choosing exercises (fix 17 F, 2026-12-01) | Kept |

## 8. Not read or not used

- Lab results from scanned reports (`document_extraction`): raw OCR text that includes personal details; only 107 documents exist.
- Neo4j: only the dataanalysis dashboard uses it, and it holds a copy of data already in the clinic DB.
- The reference DB's `rag_chunks`, `demo_gif` and `video_catalog` (section 1).
