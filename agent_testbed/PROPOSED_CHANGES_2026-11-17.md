# Proposed changes, 17 November 2026: joint, back, hand and skin

**Built 2026-11-17** (all sections). 357 tests pass. One correction from building: the hand-pain example plan in section 8 has Glute Bridge in the leg slot (the general order), not Sit to Stand.

For review before anything is built. Values come from our research
(`research/JOINT_AND_BACK_PAIN.md`, `research/SKIN.md`); as everywhere in the
POC they are provisional ("product-team, not clinically reviewed") and the
doctor can change them later. Nothing reaches a patient without a doctor's
approval, as today.

Summary:
1. Fix how aliases overlap (code), so short phrases stop misfiring.
2. New aliases for knee, back, hand, nerve and skin wording.
3. Three new conditions: `hand_pain`, `skin_condition`, `skin_infection`.
4. Six new exercises: 4 for the hands, Wall Pelvic Tilt, Mini Squat.
5. Safety grid: new rows, back-pain ranks redone, a few knee changes.
6. Plans: a hand slot for hand patients (code).
7. Tests.

## 1. Alias overlap fix (code: `agent/conditions.py`)

**Problem:** a short alias also matches inside a longer one. Found by
checking every alias pair in `data/condition_aliases.csv`:

| Short phrase | Inside | Today | After the fix |
|---|---|---|---|
| `joint pain` → doctor | `knee joint pain` → knee | Knee patient sent to a doctor (KNOWN_ISSUES #1) | Knee only |
| `diabetes` → diabetes | `pre diabetes` → prediabetes | **Prediabetes patient also treated as diabetic** | Prediabetes only |
| `htn` → BP | `uncontrolled htn`, `htn urgency` → BP not controlled | Harmless (stricter one wins) | Not controlled only |
| `dm` → diabetes | `uncontrolled dm` | Harmless | Not controlled only |
| `djd knee` / `djd spine` | `djd knee spine` etc. | Both codes, on purpose | Both codes (see below) |

**Change:**
- When two alias phrases match the same text and one lies inside the other
  (same words, same place), keep only the longer one.
- An alias may list more than one code, separated by `|`. The four "djd
  knee spine" rows become one code list each, so they still give knee and
  spine:

| phrase | code (new) |
|---|---|
| djd knee spine | `spondylosis\|arthritis_knee` |
| djd knee and spine | `spondylosis\|arthritis_knee` |
| djd spine knee | `arthritis_knee\|spondylosis` |
| djd spine and knee | `arthritis_knee\|spondylosis` |

This makes no rule less strict except #1 (knee joint pain), which was a bug.

## 2. New aliases (`data/condition_aliases.csv`, source `text`)

| phrase | code | note |
|---|---|---|
| **Knee** | | |
| oa knees | arthritis_knee | plural |
| knees pain | arthritis_knee | plural |
| knee pains | arthritis_knee | plural |
| osteoarthritis knee | arthritis_knee | |
| **Back** | | |
| lba | chronic_back_pain | KNOWN_ISSUES #9 |
| lumbago | chronic_back_pain | covers "acute lumbago" |
| lumbar pain | chronic_back_pain | |
| **Nerve root (doctor decides)** | | |
| radiculopathy | neurological | |
| radiating pain | neurological | |
| sciatic pain | neurological | |
| **Joint not named (doctor decides)** | | |
| arthritis | other_unlisted | safe only after the overlap fix ("knee arthritis" keeps knee) |
| osteoarthritis | other_unlisted | same; "osteoarthritis knee" keeps knee |
| djd | other_unlisted | KNOWN_ISSUES #9, bare DJD |
| **BP shorthand** | | |
| ht | bp_any | KNOWN_ISSUES #9; diagnoses and complaints only (vitals aren't matched) |
| **Hand (new code)** | | |
| hand pain | hand_pain | #32's latest visit, ignored today |
| hand joint pain | hand_pain | |
| finger pain | hand_pain | |
| fingers pain | hand_pain | |
| finger joint pain | hand_pain | |
| hand oa | hand_pain | |
| oa hand | hand_pain | |
| hand osteoarthritis | hand_pain | |
| trigger finger | hand_pain | |
| stiff fingers | hand_pain | |
| **Skin (new code)** | | |
| eczema | skin_condition | #31 |
| dermatitis | skin_condition | covers atopic / contact dermatitis |
| lsc | skin_condition | lichen simplex chronicus |
| lichen simplex | skin_condition | |
| psoriasis | skin_condition | same sweat and friction advice |
| tinea | skin_condition | covers tinea cruris / corporis, "recalcitrant tinea" |
| fungal infection | skin_condition | |
| ringworm | skin_condition | |
| ring worm | skin_condition | |
| **Active skin infection (new code, refer)** | | |
| herpes zoster | skin_infection | shingles |
| shingles | skin_infection | |
| cellulitis | skin_infection | |
| abscess | skin_infection | |

Left out on purpose: `itching` alone (too vague), `muscle spasm`, `cramp`,
`leg pain` (not exercise conditions; the AI can mention them).

## 3. New warning complaints (`data/warning_complaints.csv`)

Back-pain red flags. Each sends the patient to a doctor, like tingling.

| phrase | label |
|---|---|
| leg weakness | Leg weakness or bladder change |
| weakness in legs | Leg weakness or bladder change |
| weakness in leg | Leg weakness or bladder change |
| foot drop | Leg weakness or bladder change |
| loss of bladder control | Leg weakness or bladder change |

("Weakness" alone isn't added: "general weakness" is in many records.)

## 4. New conditions (`data/conditions.csv`)

| condition_code | display_name | bucket | notes |
|---|---|---|---|
| hand_pain | Hand or finger pain | supported | Hand exercises daily; the benefit lasts only while they continue (EULAR 2018). Move slowly; a little ache that settles within an hour is fine. Numbness or tingling in the hand: doctor first. |
| skin_condition | Skin problem (eczema, fungal infection) | supported | Exercise when it is cool, in loose cotton clothes. Afterwards wash with lukewarm water, dry well (skin folds, feet), change into dry clothes and use your moisturiser. Don't share towels. If the skin is broken or oozing, do lighter exercise and tell your doctor. |
| skin_infection | Active skin infection or shingles | refer | Rest until it has healed; a doctor writes the plan. |

**Notes on existing conditions** (the AI reads these; until "condition
advice on the plan" is built they reach the doctor, not the patient):

| condition_code | notes (new) |
|---|---|
| chronic_back_pain | Keep active; bed rest doesn't help. Stop and tell your doctor if pain spreads below the knee, or the leg tingles or feels weak. |
| arthritis_knee | Some knee pain during exercise is fine if it settles by the next day. If it is worse the next day, do less. Avoid kneeling and deep squatting. |

## 5. Time windows (`data/time_windows.csv`)

| what | counts_from | days | note |
|---|---|---|---|
| skin_infection | diagnosis | 30 | POC value: shingles and skin infections usually settle in 2–4 weeks |

## 6. New exercises (`data/activity_taxonomy.csv`)

All: `reviewer` = product-team (not clinically reviewed), `reviewed_at` =
2026-11-17, `breath_hold` FALSE, `impact` low, `progression_axis` amount,
`progression_step` 2, `plausible_max_total` 500, no images. New
`body_part` value `hand`.

| activity_type | display_name | type | intensity | position | body_part | prescription | sets × amount | rest s | each side | max sets / amount | priority |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fist_open | Make a Fist | mobility | light | chair | hand | reps | 2 × 5 | 15 | yes | 3 / 10 | 28 |
| finger_spread | Finger Spread | mobility | light | chair | hand | reps | 2 × 5 | 15 | yes | 3 / 10 | 29 |
| thumb_touch | Thumb to Fingertips | mobility | light | chair | hand | reps | 2 × 5 | 15 | yes | 3 / 10 | 30 |
| towel_squeeze | Towel Squeeze | strength | light | chair | hand | reps | 2 × 5 | 30 | yes | 3 / 10 | 31 |
| wall_pelvic_tilt | Wall Pelvic Tilt | strength | light | standing | core | reps | 2 × 5 | 30 | no | 3 / 12 | 32 |
| mini_squat | Mini Squat (holding a chair) | strength | light | standing | lower | reps | 2 × 5 | 60 | no | 3 / 12 | 33 |

**Steps** (the `instructions` column, `|` between steps):

- **Make a Fist:** Sit with your forearm resting on a table. | Slowly bend
  your fingers into a loose fist, with your thumb across the outside of your
  fingers. | Hold for 2 seconds, then open your hand wide and straighten
  your fingers. | Move slowly. A little ache is fine; stop if it hurts more.
  Then do the other hand.
- **Finger Spread:** Rest your hand flat on a table, palm down. | Spread your
  fingers as wide as is comfortable. | Hold for 2 seconds, then bring them
  back together. | Then do the other hand.
- **Thumb to Fingertips:** Sit with your hand open. | Touch the tip of your
  thumb to the tip of your first finger, making an "O". | Open your hand,
  then touch the next finger, and so on to the little finger. That is one
  repetition. | Then do the other hand.
- **Towel Squeeze:** Roll a small towel and hold it in your hand. | Squeeze
  gently for 3 seconds, breathing normally. Don't hold your breath. | Relax
  your hand. | Then do the other hand.
- **Wall Pelvic Tilt:** Stand with your back against a wall, feet a small
  step forward, knees slightly bent. | Breathe out and gently press the
  small of your back flat against the wall by tightening your tummy. | Hold
  for 2 seconds, breathing normally, then relax.
- **Mini Squat:** Stand behind a sturdy chair and hold the backrest, feet
  hip-width apart. | Bend your knees a little, as if starting to sit, keeping
  your back straight and your knees over your toes. Go only a quarter of the
  way down. | Breathe out as you straighten up. Stop if knee pain increases.

Synonyms: fist_open "make a fist|fist|hand open close"; finger_spread
"finger spread|spread fingers"; thumb_touch "thumb touch|thumb opposition";
towel_squeeze "towel squeeze|grip|hand grip"; wall_pelvic_tilt "pelvic tilt|
wall tilt"; mini_squat "mini squat|quarter squat|chair squat hold".

Why these: hand exercises from the EULAR 2018 trials (motion, then grip
strength); pelvic tilt as a no-floor back exercise in place of Dead Bug;
mini squat as the standard knee-arthritis strengthening move.

## 7. Safety grid (`data/safety_grid.csv`)

### 7a. Rows for the 6 new exercises, every supported condition

23 supported conditions (21 today + `hand_pain` + `skin_condition`) × 6 =
138 rows. **Default: "safe"**, the usual note, rank after the existing 27
(28–33). Exceptions:

| condition | exercise | verdict | rank | note |
|---|---|---|---|---|
| arthritis_knee | mini_squat | modify | 4 | Bend only a little, hold the chair, knees over toes; stop if knee pain increases. |
| arthritis_hip | mini_squat | modify | 6 | Bend only a little and hold the chair; stop if hip pain increases. |
| sprain_strain | mini_squat | modify | 28 | Only if the injured joint is not the knee or ankle; stop at any pain. |
| herniated_disk, degenerative_disc, spinal_stenosis | mini_squat | modify | 28 | Keep the back straight; stop if leg pain, numbness or tingling starts. |
| chronic_back_pain, spondylosis, herniated_disk, degenerative_disc, spinal_stenosis | wall_pelvic_tilt | safe | 3 | (usual) |
| bp_controlled, diabetes_controlled, prediabetes | towel_squeeze | modify | 31 | Squeeze gently and breathe normally; don't hold your breath. |
| carpal_tunnel | fist_open, finger_spread, thumb_touch | safe | 1, 2, 3 | (usual) |
| carpal_tunnel | towel_squeeze | modify | 4 | Squeeze gently; stop if tingling or numbness starts. |
| gout | fist_open, finger_spread, thumb_touch, towel_squeeze | modify | 28–31 | Skip during a flare (hot, swollen joint). |

### 7b. New conditions: all 33 exercises

- **hand_pain:** all "safe" except:
  - Wall Push-up: modify, "Puts weight through the hands. Push on fists or
    skip it if the hands hurt."
  - Ranks: Make a Fist 1, Finger Spread 2, Thumb to Fingertips 3, Towel
    Squeeze 4, Walking 5, then the general order.
- **skin_condition:** all "safe" except:
  - Running: modify, "Heavy sweating can bring on itch. During a flare,
    walk instead; shower and dry soon after."
  - Ranks follow the general order, Walking first.
- **skin_infection:** refer, so no rows are needed (a doctor writes the
  plan, as for the other refer codes).

### 7c. Back-pain ranks redone (`chronic_back_pain`)

| rank | exercise | verdict |
|---|---|---|
| 1 | Walking | safe |
| 2 | Marching on the Spot | safe |
| 3 | Wall Pelvic Tilt (new) | safe |
| 4 | Sit to Stand | safe |
| 5 | Glute Bridge | safe |
| 6 | Side Leg Raise | safe |
| 7 | Calf Raise | safe |
| 8 | Dead Bug | modify (as now) |
| 9 | Seated Marching | safe |
| 10 | Slow Breathing | safe |
| 11 | Standing on One Leg | safe |
| 12 | Heel-to-Toe Walk | safe |
| 13 | Chair Hamstring Stretch | safe |
| 14 | Seated Side Stretch | modify (as now) |
| 15+ | the rest, old order; Neck Hold, Wrist Circles, Running, Seated Hamstring Stretch last | as now |

### 7d. Knee changes (`arthritis_knee`)

- Mini Squat rank 4 (above); ranks 4–27 shift down by one.
- Glute Bridge and Dead Bug: safe → **modify**, "Getting down to the floor
  and up loads the knee. Skip it if kneeling or getting up hurts." (The
  research: kneeling and deep bending load an arthritic knee most.)

## 8. Plans: a hand slot (code: `store/plans.py`)

Today a plan has fixed slots: walking, leg strength, upper-body strength,
balance, breathing (5). Hand exercises fit none of them.

- **Hand exercises only for hand patients:** `candidates()` leaves out
  `body_part = hand` exercises unless the patient has `hand_pain` or
  `carpal_tunnel`. Other patients' plans don't change.
- **Hand slot:** for a hand patient, the upper-body strength slot becomes a
  "hand" slot (the best 3 hand exercises, by rank). Reason: Wall Push-up
  puts weight through painful hands, and this keeps the plan at 5.
- Example, hand pain alone: Walking, Glute Bridge, **Make a Fist**,
  Standing on One Leg, Slow Breathing.

## 9. Tests (backend/tests)

- Overlap: "knee joint pain" → knee only; "pre diabetes" → prediabetes only;
  "uncontrolled htn" → not controlled only; "djd knee spine" → knee and
  spine; "multiple joint pain" → other_unlisted; "knee arthritis" → knee
  only (after adding `arthritis`).
- New aliases: one test per group (hand, skin, skin infection, nerve root,
  lba, ht).
- Warning: "weakness in legs" → doctor; "general weakness" → not.
- Skin infection counts 30 days, then shows as "Not counted, too old".
- Grid: every supported condition has a rule for every exercise (the
  existing consistency test covers the new rows).
- Plans: hand patient gets a hand slot and no Wall Push-up; a non-hand
  patient never gets a hand exercise; 600 random drafts still pass.

## 10. What this does to the test patients

| # | Patient | Today | After |
|---|---|---|---|
| 31 | 0017c9d8, eczema | Doctor (94 °F flags: data) | Still doctor for the data flags; eczema now found as `skin_condition` with its advice |
| 32 | bdbdc1f3, knee/back/hand | Doctor (tingling; multiple joint pain) | Still doctor; hand pain now found (`hand_pain`), plus `arthritis`/`osteoarthritis` lines |
| 33 | 6959e408, BP + tinea | AI draft | AI draft, now with `skin_condition` and its advice |
| 29, 30 | bd8b445c, 016e4c77 | Doctor | Doctor (unchanged); 016e4c77's eczema now found |

## 11. Docs to update after building

`DATA_FLOW.md` (row counts, overlap rule), `EXERCISE_FIT_TRACKER.md`
(step 6: knee and back, hand, skin), `KNOWN_ISSUES.md` (#1 and #9 resolved),
`TESTING_CHECKLIST.md` (retest #31–33), work summary for the day.
