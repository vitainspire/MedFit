# 20. The balance slot follows the patient (built, 3 Dec 2026)

Status: **built 3 Dec 2026** with the suggested decisions (60+; balance stays when nothing fits the main
condition; breathing unchanged); 753 tests pass (`tests/test_balance_slot.py`, 8 new; one fix 19 test changed
on purpose and one added). Checked on screen 3 Dec (P1, P2, P3) and 8 Dec (P1, P2, P3, P5): passed. One detail added while building: the replacement is a
strength, mobility or stretch exercise only, so it never takes Slow Breathing from its own place. On screen the
exercise shows by its display name: Standing Hip Abduction is **Side Leg Raise**.

## Why

P1 (`6959e408`, 57 M, main condition BP) gets Standing on One Leg in every
draft, with the honest why "BP: safe for it, but not aimed at it". It isn't
there for BP. It is there because **every plan has the same fixed shape**
since 16 Nov (`store/plans.py` `SLOTS`): walking, leg strength, upper-body
strength, **balance**, breathing. The balance slot came from the general
guidelines (a rounded plan for everyone), not from any condition.

What our research says about balance:

| Who | Balance advised? | Source |
|---|---|---|
| Everyone 65+ | Yes, 3+ days a week (falls) | WHO 2020 (`research/HYPERTENSION.md`, `ASTHMA.md`) |
| Diabetes 60+ | Yes, 2–3 days a week | ADA, WHO 2022 (`research/DIABETES.md`); our diabetes balance line is already shown only at 60+ (`OLDER_AGE`) |
| Under-weight (BMI < 18.5) | Strength and balance first | `research/SOURCES_LOW_BP_UNDERWEIGHT_CKD.md` (frailty) |
| BP, asthma, thyroid, knee, under 60 | **No** specific evidence | `HYPERTENSION.md`; `THYROID.md`: "no lines for balance … no thyroid-specific evidence" |

So for P1 (57, BP) the balance place does nothing for his main condition,
while our research has BP-lowering strength exercises (about 4-5 mmHg) left
unused.

## The rule

When a draft is made:

1. **Keep the balance slot** if any of these is true:
   - age 60 or over (`OLDER_AGE`, the age our diabetes balance line already uses);
   - BMI under 18.5 (`UNDERWEIGHT_BMI`);
   - no main condition (fix 19 step 3: a general plan keeps its general shape).
2. **Otherwise the balance slot becomes a "main condition" slot:** the best
   allowed exercises that our research links to a main condition
   (`exercise_benefits.csv`), not already offered in another slot, never a
   holding (isometric), walking-type or hand exercise. Same ranking and same
   3 options for the AI as any slot.
3. **If that slot has no option** (e.g. asthma: our asthma lines are only for
   walking-type and breathing exercises, already in their own slots), the
   balance slot stays.
4. **The doctor sees it** in "Why this draft", after the main condition line:
   "No balance exercise: under 60, and BP is the main condition; Standing Hip
   Abduction added for BP instead. Add a balance exercise if you want one."
   The doctor can still add Standing on One Leg with "+ Add an exercise".

Nothing else changes: the safety grid, readings, cards and doses decide what
is allowed exactly as now; this only changes which allowed exercise fills one
place.

### On our test patients

| Patient | Age, main | Balance slot | Why |
|---|---|---|---|
| **P1** 6959e408 | 57, BP | **→ Standing Hip Abduction** (or Mini Squat; the AI picks one of the options) | under 60; BP has strength lines not yet offered |
| P2 069d26fe | 57, asthma | stays | no asthma line outside walking and breathing |
| P3 30ca6dbf | 66, asthma | stays | 60+ |
| P5 1123000d | 48, diabetes | → a diabetes strength exercise | under 60 (the "older people" balance line isn't shown to her anyway) |
| 2da101ea | thyroid | → a thyroid strength exercise if one is left, else stays | depends on her age (to check) |
| 882c28d0 | no main | stays | no main condition |

P1's slots computed on our data (in memory, 3 Dec): leg strength options
Sit to Stand, Calf Raise, Seated Knee Extension; upper body Wall Push-up;
the BP exercises not yet offered: Standing Hip Abduction (rank 8), Mini
Squat (rank 33). So P1's plan would be Walking, Sit to Stand, Wall Push-up,
**Standing Hip Abduction**, Slow Breathing: every one with a BP research
line.

## Decisions to take

| | Question | Suggested |
|---|---|---|
| 1 | Age to keep balance: 60 (our `OLDER_AGE`, ADA for diabetes) or 65 (WHO, everyone)? | 60: one age across the app |
| 2 | Keep balance for a main condition with no option (asthma) or leave the slot empty (4 exercises)? | Keep balance: a fuller plan, and it's safe |
| 3 | The breathing slot for a main condition without breathing evidence (knee, thyroid): change it too? | Not now: breathing is the cool-down, short and safe; look again later |

## Build steps (outline; snippets when agreed)

1. **`store/plans.py`**:
   - `plan_shape(main: list[str], age, bmi) -> dict`: `{"balance": bool,
     "main": main}` by the rule above.
   - `plan_slots(allowed, shape=None)`: with `shape` and no balance, the
     balance slot is replaced by `("main condition", fits)` where `fits(e)` is
     "`e["benefit_by_code"]` has a main code, not isometric, not hand". An
     empty main slot falls back to balance. `shape=None` is today's
     behaviour (every existing test unchanged).
   - `balanced_plan(allowed, picks, shape=None)` and `starter_exercises(…,
     shape=None)` pass it on.
2. **`agent/draft.py`**: `build_draft()` works out `shape` once, right after
   fix 19's `main`, and passes it to every `plan_slots()` /
   `balanced_plan()` / `starter_exercises()` call (`_ask_ai`, `_from_ai`,
   `_rules_whys`), so the AI's options, the check and the fallback all see
   the same slots. `SLOT_WORKS` gets a "main condition" line. The "No
   balance exercise …" line goes into "Why this draft" after the main line.
3. **`agent/prompts.py`**: nothing needed: the AI already gets the slot
   names and options; the new slot's name says what it is for.
4. **Tests**: P1-like (57, BP) → no balance, Standing Hip Abduction offered;
   60+ → balance stays; BMI 17 → stays; no main → stays; asthma main → stays
   (no option); the rules draft has the same shape; the "No balance" line.
5. **On screen**: P1, Generate again (expected above); P3 (66) keeps
   balance; P2 keeps balance.

## Files

- Changed: `store/plans.py`, `agent/draft.py`, `tests/` (new
  `test_balance_slot.py`), `DATA_FLOW.md` section 4a, `EXERCISE_FIT_TRACKER.md`
  (step 5, the balanced plan).
