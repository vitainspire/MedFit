# Work summary, 17 November 2026

## In short

Yesterday we tested 3 of the colleague's 5 dashboard patients; all had BP or
diabetes, the conditions we had already researched. The other 2 had
conditions we had never covered: **eczema** (#31) and **knee, back and hand
pain** (#32). Today:
- **Researched** knee, back and hand pain, and skin conditions, from the
  international guidelines.
- **Built** what the research showed was missing: new conditions, 6 new
  exercises (4 of them for the hands), safety rules for all of them, and
  better ordering of the back-pain exercises.
- **Fixed two bugs in how the agent reads the record.** One sent knee
  patients to a doctor by mistake and treated prediabetes as diabetes. The
  other let a computer's reading of scanned papers overwrite what the doctor
  typed (this gave #31 a false "high BP").
- **Found problems in the colleague's scan reading** (OCR) and wrote them up
  for her.

As always, **nothing reaches a patient until a doctor approves the plan**.
All new values are POC values from the research ("not clinically reviewed").

## 1. Research: the two patients we couldn't handle

| # | Patient | Record | What our app did before today |
|---|---|---|---|
| 31 | 0017c9d8, 36 F | Eczema at all 8 visits | Eczema not recognised at all |
| 32 | bdbdc1f3, 46 F | Knee arthritis, low back pain, hip pain, hand pain, tingling | Knee and back recognised, but those rules were never researched; hand pain ignored |

Two research documents, same layout as the earlier BP, diabetes and asthma
research (what the evidence says, then what we propose for the app):
`research/SKIN.md` and `research/JOINT_AND_BACK_PAIN.md`.

### 1a. Skin: eczema and fungal infection (#31; also #30 and #33)

**What we looked at:** the National Eczema Association and Mayo Clinic advice
on exercising with eczema, and Mayo Clinic and the American Family
Physician on fungal skin infections (tinea, "ringworm").

**What the research says:**
- **Exercise is safe and shouldn't be avoided.** No guideline limits any
  type of exercise for eczema or fungal infection.
- **The real problem is sweat and heat.** Sweat dries into a salty layer on
  the skin that irritates it and brings on the itch (eczema). Fungus grows in
  warm, moist skin folds: groin, inner thighs, feet (fungal infection).
- **Rubbing** on the sore areas (tight clothes, tight shoes) makes both worse.

**The precautions, and why:**

| Precaution | Why |
|---|---|
| Exercise in a **cool, airy place** or at a cool time of day (morning, evening) | Less sweat and heat, so less itch |
| Wear **loose cotton clothes**; no tight or synthetic clothes | Cotton lets sweat dry; loose clothes don't rub |
| **Wash soon after** exercise, with lukewarm water (not hot), 5–10 minutes | Removes the sweat before it dries on the skin; hot water dries the skin out |
| **Dry well**, especially skin folds and between the toes; dry the infected area last | Fungus needs moisture; drying it last avoids spreading it |
| **Change into dry clothes**, underwear and socks | Damp clothes keep the skin moist |
| Put on the **moisturiser** after washing (eczema) | Eczema skin is dry; this protects it |
| **Don't share towels**; wash them after use | Fungal infection spreads by towels |
| **Drink water** | Replaces what is lost in sweat |
| During a bad **flare**, do **lighter exercise** (walking, stretching, breathing) | You don't need to sweat heavily to benefit |
| **Broken, oozing or infected skin, or fever:** pause and tell the doctor | May be an infection that needs treatment first |

**What we put in the app:** a new condition, "Skin problem", that carries
this advice in plain words for the patient. All exercises stay allowed, with
one caution: Running ("heavy sweating can bring on itch; during a flare,
walk instead"). Shingles, cellulitis and abscess are a separate condition,
"Active skin infection": a doctor writes the plan, and it counts for 30
days (they usually heal in 2–4 weeks).

**Still to build:** the advice reaches the doctor and the AI today; showing
it on the patient's plan page is an open item (`POC_GAPS.md` section 4).

### 1b. Knee, back and hand pain (#32)

**What we looked at:** the main guidelines: OARSI 2019 and NICE 2022 (knee
arthritis), WHO 2023 (long-standing low back pain), EULAR 2018 (hand
arthritis).

**What the research says, and the precautions:**

| Problem | What helps | Precautions |
|---|---|---|
| **Knee arthritis** | Exercise is a core treatment in every guideline: thigh and hip strengthening, plus walking | Some pain at the start is expected; pain that settles by the next day is fine; if it's worse the next day, do less. Avoid kneeling and deep squatting; getting down to the floor loads the knee most |
| **Long-standing back pain** | Structured exercise (WHO 2023); keep active; bed rest doesn't help | **Stop and see the doctor** if pain spreads below the knee, the leg tingles or feels weak, or bladder control changes (signs of a pinched nerve) |
| **Hand pain / hand arthritis** | Hand exercises for everyone (EULAR 2018): small gains in pain, stiffness and grip | The benefit lasts only while they continue, so daily; move slowly; **tingling or numbness in the hand: doctor first** (a nerve, not the joint) |

**For #32 specifically:** tingling in her legs (with back pain) and in her
hand means a doctor should see her before any exercise plan. Our rules
already do this, and the research confirms it is the right call.

**What we put in the app:** see section 2.

## 2. What we built

Proposed first (`PROPOSED_CHANGES_2026-11-17.md`), reviewed, then built.

| Area | Before | Now |
|---|---|---|
| **Conditions** | 31 | 34: "Hand or finger pain", "Skin problem" (eczema, fungal infection; with its advice), "Active skin infection or shingles" (a doctor writes the plan; counts for 30 days) |
| **Exercises** | 27 | 33: Make a Fist, Finger Spread, Thumb to Fingertips, Towel Squeeze (hands); Wall Pelvic Tilt (back, standing, instead of a floor exercise); Mini Squat holding a chair (knee) |
| **Safety rules** (exercise × condition) | 567 | 759 |
| **Wordings recognised** (aliases) | 151 | 191: e.g. "LBA", "lumbago", "oa knees", "hand pain", "eczema", "tinea", "shingles", "HT" (BP) |
| **Warning signs** that send a patient to a doctor | 36 | 41: leg weakness, foot drop, loss of bladder control (back-pain red flags) |

Also:
- **Back pain:** the exercise order is redone from the research. Walking,
  marching, pelvic tilt and sit-to-stand come first; a floor exercise was
  first before.
- **Knee pain:** floor exercises are now "with caution" (getting down to the
  floor loads the knee).
- **Hand patients:** their plan gets a hand exercise in place of the
  upper-body one (a wall push-up puts weight on painful hands). Other
  patients never get hand exercises.
  Example plan for hand pain: Walking, Glute Bridge, Make a Fist, Standing on
  One Leg, Slow Breathing.

### 2a. Clearer reasons on each exercise (afternoon)

The doctor's review card now shows **why each exercise was chosen, under the
exercise itself**; "Why this draft" keeps only the short summary.

The reasons were generic ("strengthens the legs"), because the AI is not
allowed to make medical claims. We first wrote the reasons ourselves from
the research, then settled on a mix (**plan C**):

- **The AI writes the reason for every exercise**, in its own words, specific
  to the patient.
- **Our research is its only source of health facts:** 60 evidence lines in
  a new file, `data/exercise_benefits.csv` (BP, diabetes, knee, hip, back,
  hand, asthma, skin), each with its source.
- **A check in code:** if the AI writes a number that isn't in that evidence
  (or the patient's own age and BMI), its line is dropped and our research
  line is shown instead. So the AI can't invent "lowers BP by 12 mmHg".
- Where we have no evidence, the AI only says what the exercise works
  (strength, balance, breathing) and how that fits the patient.

Example of a research line the AI may quote (BP): "walking-type exercise
lowers resting BP by about 4–7 mmHg, and one session keeps it lower for up
to a day".

A retest found the AI answering with the plan parts' names ("leg strength")
instead of exercises, so the rules drafted the plan, with no reasons. Fixed:
a part's name now means that part's best fit, the prompt says so plainly,
and a rules draft shows a reason under each exercise too.

The AI also now gets the conditions' advice, so the patient's instructions
include it. The skin advice was split: everyone dries well and changes into
dry clothes; **eczema** gets "moisturise after drying"; **fungal infection**
gets "keep the area dry, no cream unless prescribed" (a first test had the AI
tell a tinea patient to moisturise).

## 3. Bugs found and fixed

### 3a. Short wordings matching inside longer ones

The agent recognises conditions by looking for phrases in the diagnosis
text. A short phrase also matched inside a longer one:
- "**knee joint pain**" also matched "joint pain" (= joint not named, doctor
  decides), so knee patients were sent to a doctor for no reason (open since
  26 Oct).
- "**pre diabetes**" also matched "diabetes", so a prediabetes patient was
  treated as diabetic. New, found today by checking every pair of phrases.

**Fix:** the longest matching phrase wins.

### 3b. Scanned papers overwrote what the doctor typed

For each visit the colleague's API gives two things:
1. what the doctor **typed** into the clinic system, and
2. what her model **read from scanned papers** uploaded for that visit (OCR).

Our code read both as the same field, and the scan won. For #31, a scan said
"HTn G6A2B1C0" where the doctor had typed "Eczema", so the agent said
**"BP under control"** for a patient with no BP problem, and the AI wrote
"there is also a diagnosis of high blood pressure".

**Fix:** the doctor's typed value always wins; a scan is used only when
nothing was typed. Checked on the 5 dashboard patients: 6 wrong fields in 2
patients before, none now.

## 4. Testing #31 (eczema)

| | Before today | Now |
|---|---|---|
| Conditions | "BP under control" (false) | "Skin problem" only |
| Result | Doctor writes the plan | Doctor writes the plan |
| Why | 3 temperature readings of 94 °F flagged critical by the clinic | Same |

The 94 °F readings are almost certainly typing errors (34.4 °C would be
severe hypothermia), but the clinic's own system flags them as critical.
**Decided today: keep our rule as it is** (any critical flag → doctor). Safest.

#32 (knee, back, hand) is expected to go to a doctor because of tingling in
the legs and hand; to test after the restart.

## 5. Reported to the colleague (her scan reading)

Checked against her API's `/patients/{id}/timeline` endpoint:
1. **Old prescriptions linked to the next visit:** many scans are the
   previous visit's paper (the follow-up date printed on the paper shows
   which visit).
2. **Form headings read as a diagnosis:** "BP pulse SPo2 Sign" (#31, 10 Sep).
3. **Medicine lines read as lab results:** "LOBET GM CREAM: 10".
4. **To check against the image:** "HTn G6A2B1C0" (#31, 14 Jul) and
   "Dysmenorrhea" (#30, 1 Aug).

## Checks

- **368 automatic tests pass** (307 yesterday; 61 new today).
- All checks on the colleague's API and our temporary database only **read**
  data; no AI was run for the checks.
- **Not yet live:** the backend must restart (or we push, and Render
  restarts) to load today's changes. Not committed yet.

## Decisions today

| Decision | Why |
|---|---|
| For the POC, missing rules and values come from our research, not left for the doctor | Keeps the POC moving; every value is marked "not clinically reviewed" and the doctor still approves every plan |
| Hand exercises only for hand or wrist pain | Not useful for others; keeps their plans as they are |
| The doctor's typed record wins over scanned papers | Scans are often from another visit or misread |
| Critical temperature flags still send the patient to a doctor | Safest; the readings are a data problem to fix at the source |

## Next

- Restart / push, then test #32 and retest #30, #31 and #33.
- The colleague's answers on the scan problems.
- Still open from yesterday: the "no BP medicine since…" flag
  (`PENDING_CHANGES.md` 2).
