# 21. "Why" parts only from our research, and obesity research lines (plan, 3 Dec 2026)

Status: **built 3 Dec 2026**; 744 tests pass (3 new; 8 existing tests changed on purpose: they expected
parts with no research line). Checked on screen 3 Dec (P1, P2, P3) and 8 Dec (P1, P2, P3, P5): passed. Follows fix 19 (the main condition).

## Why

882c28d0 (`882c28d0-ccdf-49aa-9bb0-3f40fa4d1efa`, 63, knee arthritis and
tinea, no main condition), draft of 3 Dec:

| Exercise | AI's "why" | Our research for knee + this exercise |
|---|---|---|
| Walking | Knee: walking is a core part of knee arthritis care | yes |
| Seated Knee Straightening | Knee: stronger thighs support the knee | yes |
| Wall Push-up | **Knee: arm strength without knee load** | none |
| Standing on One Leg | **Knee: steadier balance around the knee** | none |
| Slow Breathing | **Knee: calm breathing between knee exercises** | none |

Three of five are made up. P1's "Weight: …" parts are the same kind: we have
**no obesity research lines at all**, so every "Weight" part is AI text.

Two causes:
1. The prompt says "give at least one part for every exercise", and
   "without EVIDENCE … explain in general terms from your own knowledge". So
   for an exercise that helps none of the patient's conditions, the AI makes
   a reason up.
2. `why_parts()` checks only numbers, claim words and length; a part with no
   number passes. Fix 19 drops an unbacked part only for the main condition.

## The rule

1. **An AI part is kept only when our research has a line for that condition
   and that exercise** (`data/exercise_benefits.csv`), and it passes the
   checks it has today (numbers from that line, no claim words, short). For
   every condition, main or not.
2. **The main condition stays first** (fix 19): the AI's checked part, else
   our research line, else "<label>: safe for it, but not aimed at it".
3. **An exercise left with no part shows the plain line of its place in the
   plan**, already in code (`SLOT_WORKS`, `CORE_WHY`):
   - "Upper-body strength: works the arm, shoulder and chest muscles."
   - "Balance: trains steadiness on the feet."
   - "Breathing: slow, controlled breathing to end the session."
   - "Leg strength: works the leg muscles used to stand up and walk."
4. **The prompt** asks for parts only where the option has EVIDENCE for that
   condition; an exercise may have none.

### 882c28d0 after the fix (no main condition)

| Exercise | Why |
|---|---|
| Walking | Knee: walking is a core part of knee arthritis care · Tinea: cool hours limit sweat… |
| Seated Knee Straightening | Knee: stronger thighs support the knee |
| Wall Push-up | Upper-body strength: works the arm, shoulder and chest muscles. |
| Standing on One Leg | Balance: trains steadiness on the feet. |
| Slow Breathing | Breathing: slow, controlled breathing to end the session. |

With Knee made main: "Knee: safe for it, but not aimed at it" first on the
last three (fix 19), then nothing invented.

## Obesity research lines

So that true "Weight" parts stay (P1), add obesity rows to
`data/exercise_benefits.csv`, and a short `research/OBESITY.md` with the
sources (like our other research files). Checked 3 Dec:

- **ACSM position stand 2009** (Donnelly et al., *Med Sci Sports Exerc*
  41(2), [PubMed 19127177](https://pubmed.ncbi.nlm.nih.gov/19127177/)):
  150–250 minutes a week of moderate activity gives only modest weight loss;
  more than 250 minutes a week is linked to clinically significant weight
  loss; resistance training alone does little for weight, but adds lean mass.
- **Vissers 2013** (meta-analysis, [PubMed 23409182](https://pubmed.ncbi.nlm.nih.gov/23409182/)):
  aerobic exercise without diet reduced belly (visceral) fat in overweight
  adults, even after 12 weeks.
- **Sardeli 2018** (meta-analysis, [PMC5946208](https://pmc.ncbi.nlm.nih.gov/articles/PMC5946208/)):
  in older adults with obesity on a diet, resistance training prevented the
  muscle loss that diet alone caused.

The rows (POC values from research; to confirm with the doctor like the
rest of the file):

| Exercises | Line |
|---|---|
| `walk`, `march_in_place`, `seated_march`, `running` | walking-type exercise at 150-250 minutes a week gives modest weight loss, more than 250 minutes gives more, and it lowers belly fat even when weight doesn't change |
| `sit_to_stand`, `calf_raise`, `seated_knee_extension`, `standing_hip_abduction`, `mini_squat`, `glute_bridge`, `wall_pushup` | strength exercise does little for weight on its own, but it keeps muscle while losing weight with diet |

Source column: `research/OBESITY.md (ACSM 2009; Vissers 2013)` and
`research/OBESITY.md (ACSM 2009; Sardeli 2018)`.

**Not added:** balance, breathing, stretch and mobility (no obesity
evidence), the small core and hand exercises (`dead_bug`,
`wall_pelvic_tilt`, `towel_squeeze`: the evidence is for whole-body
strength training).

### P1 after the fix (main condition BP)

| Exercise | Why |
|---|---|
| Walking | BP: lowers resting BP about 4-5 mmHg · Weight: … (from the new line) · Tinea: … |
| Sit to Stand | BP: … · Weight: keeps muscle while losing weight |
| Wall Push-up | BP: … · Weight: keeps muscle while losing weight |
| Standing on One Leg | BP: safe for it, but not aimed at it (no Weight part: no evidence) |
| Slow Breathing | BP: … |

(Standing on One Leg goes if fix 20 is built.)

## Build steps

Run the tests after each step (`.venv\Scripts\python -m pytest -q` from
`backend/`; 741 now).

### 1. `agent/draft.py`, `why_parts()`

In the check, replace

```python
                and (code not in main or code in evidence)):
```

with

```python
                and code in evidence):  # fix 21: only where our research has a line for it
```

and update the docstring ("A part for a condition with no research line for
this exercise is dropped"). Nothing else: the main-first lines (fix 19) and
the slot line in `_why()` (when no part is left) already exist.

### 2. `agent/prompts.py`, `DRAFT`

- Replace "Give at least one part for every exercise you return, including
  the walking-type one (for a main condition, only where the option has
  EVIDENCE for it; an exercise may then have no part)," with "Write a part
  only where the option has EVIDENCE for that condition; an exercise may have
  none (our code then says what it trains),".
- Replace "Without EVIDENCE for that condition, explain in general terms from
  your own knowledge, with no numbers." with "Without EVIDENCE for that
  condition, write no part for it."
- The main-condition sentence (fix 19) can drop "for it, write a part only
  where …": the general rule now covers it; keep "In points, put the main
  condition's point first."

### 3. Data

- `data/exercise_benefits.csv`: the 11 obesity rows above.
- `research/OBESITY.md` (new): the three sources, what each found, the
  lines we took from them.

### 4. Tests

Existing tests that expect a part with no research line change on purpose:
- `tests/test_exercise_why.py`: `test_a_condition_with_no_research_gets_general_words`
  (Standing on One Leg, "Weight: steadier on the feet") → the balance line;
  `test_a_long_part_is_dropped` and `test_a_part_for_a_concern_or_unknown_code_or_twice_is_dropped`
  (both on Standing on One Leg) → use an exercise with research lines.
- `tests/test_main_condition.py`: the parts tests that use a made-up
  "Weight: …" part without evidence.

New:
- A part with no research line for that condition and exercise is dropped
  (882c28d0's three).
- An exercise with no part left gets its slot line.
- Obesity: Sit to Stand with an AI Weight part from the new line is kept;
  Standing on One Leg's Weight part is dropped.
- The seed: every obesity row loads (known exercise, known code).

### 5. On screen

1. 882c28d0: Generate again: Wall Push-up, Standing on One Leg and Slow
   Breathing show their slot lines; no "Knee: calm breathing…".
2. P1: Weight parts only on Walking, Sit to Stand and Wall Push-up.

## Files

- Changed: `agent/draft.py`, `agent/prompts.py`, `data/exercise_benefits.csv`,
  `tests/test_exercise_why.py`, `tests/test_main_condition.py`.
- New: `research/OBESITY.md`, a few tests (in `tests/test_exercise_why.py`).
- Docs: `DATA_FLOW.md` section 4a (the why line), `EXERCISE_WHY_NOTES.md`.
