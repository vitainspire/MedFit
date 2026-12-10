# 19. The main condition (plan, 3 Dec 2026)

Status: **built 3 Dec 2026**; 741 tests pass (21 new, `tests/test_main_condition.py`). Checked on screen 3 Dec (P1, P2, P3) and 8 Dec (P1–P5, `TEST_RUN_2026-12-08.md`): passed. One change from the plan: the "Main condition" line comes right after "This draft is for: …" (not first), so the provisional and "AI draft not used" lines stay first; the main point is put first by code.

## Why

P1 (`6959e408-f855-4f21-82b7-87a346012529`) has BP above target, obesity and
tinea. Hypertension is what the plan is for: obesity is a BMI finding and
tinea only changes a few floor exercises. But the draft treats the three the
same, and the "why" under each exercise is whatever the AI writes that run:

| Draft (P1) | "Why" for Standing on One Leg |
|---|---|
| 1 Dec 11:32 | Weight only |
| 2 Dec 10:45 | BP: adds steady standing practice to the plan |
| 2 Dec 10:47 | Weight + BP: gentle balance work alongside walking |
| 3 Dec 05:54 | Weight only |

The BP lines there are the AI filling a gap: our research has **no BP line
for Standing on One Leg** (balance training doesn't lower BP), and
`why_parts()` lets any part with no numbers through.

What we want: the code knows the patient's **main condition**, every
exercise's "why" starts with it, it is never invented, and the doctor can
change it.

### Why not the colleague's `patient_type`

Checked 3 Dec on 10 test patients (`/patients/{id}/patient-type`,
read-only). Her type answers "what does the patient keep coming to the
clinic for?", counted from words in visit diagnoses and complaints; it never
reads the conditions a doctor recorded or the health history. For P2, P5 and
2da101ea it says Skin, although a doctor recorded asthma (P2) and diabetes
(P5). So we don't use it.

## How the code decides the main condition

The record already says which conditions are long-term: the **Conditions**
section of the patient record ("What the agent sees" panel). It holds what a
doctor recorded (the API's `long_term_conditions`) and what the health
history questionnaire marks present. Visit diagnoses (e.g. "Tinea") and the
BMI are not in it.

Run when a draft is made, on the conditions that count for choosing
exercises (not crossed out, not `none`):

1. **Doctor recorded.** The conditions a doctor recorded are the main ones;
   if there are several, all of them.
2. **Else the health history.** No condition recorded by a doctor: the
   conditions from the health history (and, on the clinic DB source, the
   patient's own condition list) are the main ones; if several, all.
3. **Else none.** The draft says so, and the doctor chooses.
4. **The doctor's choice wins** while at least one of the chosen conditions
   is still active. If none is (crossed out, or gone from the record), back to
   steps 1–3, and the draft says so.

How we know where a condition came from: its evidence lines in the
assessment start with `doctor recorded` (or `recorded conditions`, the AI's
wording) or `health history` (or `patient's condition list`).

### On our test patients

| Patient | Conditions section | Main | By |
|---|---|---|---|
| P1 6959e408 | hypertension (health history) | **BP** | step 2 |
| P2 069d26fe | Asthma (doctor recorded + health history) | **Asthma** | step 1 |
| P3 30ca6dbf | Asthma (doctor recorded + health history) | **Asthma** | step 1 |
| P5 1123000d | Diabetes Mellitus (doctor recorded + health history) | **Diabetes** | step 1 |
| 2da101ea | thyroid (health history) | **Thyroid** | step 2 |
| 882c28d0 | nothing (knee and tinea only from visits) | **none: the doctor chooses** | step 3 |
| 011f5bcd (severe now) | Hypertension, Diabetes Mellitus (doctor recorded) | **BP and diabetes** | step 1, several |

## What the main condition changes in the draft

1. **Every exercise's "why" starts with the main condition(s)**, one part
   each, in the record's order, then the parts for the other conditions as
   now.
   - **The exercise has a research line for it** (`exercise_benefits.csv`,
     e.g. BP: Walking, Sit to Stand, Wall Push-up, Slow Breathing): the AI
     writes the part from that line, checked as now. If the AI leaves it out
     or it fails the check, the code shows our research line itself.
   - **No research line** (e.g. BP: Standing on One Leg): one fixed sentence
     from code, "BP: safe for it, but not aimed at it". Any AI part for it is
     dropped, so nothing is invented.
   - No new data file: the research lines we have, plus that one sentence.
2. **"Why this draft"** gets a line after the warnings, e.g. "Main
   condition: BP above target (from the health history; you can change it
   below)." With none: "No main condition: none of the active conditions was
   recorded by a doctor or in the health history. Choose one below, then
   Generate again." (Reworded 3 Dec: the old "nothing recorded" was untrue
   when the doctor had crossed out the recorded one, P1.) The AI puts the
   main condition's point first.
3. **The condition buttons** show "★ Main" with a "Not main" link on the main
   condition(s), and "Make main" on the others. After a change the doctor
   clicks "Generate again", as after crossing out.
4. **Nothing else changes:** which exercises are allowed, the doses, the
   safety grid, the cards, the ask list.

### P1 after the fix (expected)

| Exercise | Why |
|---|---|
| Walking | **BP: lowers resting BP about 4-5 mmHg** · Weight: … · Tinea: … |
| Sit to Stand | **BP: strength with movement lowers BP about 4-5 mmHg** · Weight: … |
| Wall Push-up | **BP: arm strength with movement lowers BP about 4-5 mmHg** · Weight: … |
| Standing on One Leg | **BP: safe for it, but not aimed at it** · Weight: … |
| Slow Breathing | **BP: may lower BP about 5 mmHg in trials** |

The BP wording on the first three and the last is the AI's, from our
research line (it varies a little between runs; the facts don't).

## Decisions (3 Dec)

| | Decision |
|---|---|
| 1 | The main condition comes from the record's Conditions section: doctor recorded first, else the health history, else none |
| 2 | Several in the same step: all of them are main |
| 3 | The doctor can change it |
| 4 | Not the colleague's `patient_type`; no ranking table of our own |
| 5 | No new data file: research lines we have, and "safe for it, but not aimed at it" where there is none |

## Build steps

Run the tests after each step (`.venv\Scripts\python -m pytest -q` from
`backend/`). 720 now (725 once 18a is built).

### 1. The doctor's choice: table `main_conditions` (`store/models.py`)

After `CrossedCondition`:

```python
class MainChoice(Base):
    """Fix 19 (2026-12-03): a doctor chose the patient's main condition(s),
    or went back to the record's ([]). One row per action; the latest row
    per patient is the current choice. store.main_condition"""
    __tablename__ = "main_conditions"
    __table_args__ = (Index("ix_main_conditions_patient", "patient_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36))
    codes: Mapped[list] = mapped_column(JSON, default=list)  # [] = back to the record's main conditions
    by_doctor: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
```

In `PlanProposal`, after `crossed_out`:

```python
    main_condition: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # fix 19: {codes, by, at, note}
```

`store/seed.py`, add to `ADDED_COLUMNS`:

```python
    f'ALTER TABLE "{SCHEMA}".plan_proposals ADD COLUMN IF NOT EXISTS main_condition JSON',
```

The new table is made by `create_all` on start; the column by
`ADDED_COLUMNS`. No SQL by hand. `store/plans.py` `proposal_dict()`: add
`"main_condition": p.main_condition` to what it returns.

### 2. The logic: new `store/main_condition.py`

```python
"""The patient's main condition(s) (fix 19, 2026-12-03): what the plan is
mostly for. From the record's Conditions section: the conditions a doctor
recorded, else those in the health history, else none. A doctor can change
it. Every exercise's "why" starts with it (agent.draft.why_parts)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from store.models import Condition, MainChoice

DOCTOR_RECORDED = "doctor recorded"
HEALTH_HISTORY = "health history"
_STARTS = {DOCTOR_RECORDED: ("doctor recorded", "recorded conditions"),
           HEALTH_HISTORY: ("health history", "patient's condition list")}


def source(condition: dict) -> str | None:
    """Where the record's Conditions section has it: doctor recorded, health history, or None."""
    lines = [str(x).strip().lower() for x in condition.get("evidence") or []]
    for kind in (DOCTOR_RECORDED, HEALTH_HISTORY):
        if any(line.startswith(_STARTS[kind]) for line in lines):
            return kind
    return None


def from_record(assessment: dict, active: list[str]) -> tuple[list[str], str | None]:
    """(codes, kind): the doctor-recorded conditions, else the health history ones, else ([], None)."""
    by_code = {c["code"]: c for c in assessment.get("conditions") or []}
    found = {code: source(by_code.get(code, {})) for code in active}
    for kind in (DOCTOR_RECORDED, HEALTH_HISTORY):
        codes = [c for c in active if found[c] == kind]
        if codes:
            return codes, kind
    return [], None


def choose(db: Session, patient_id: str, assessment: dict | None, active: list[str]) -> dict:
    """{codes, by, at, note}. by: a doctor's id, "doctor recorded", "health
    history" or "none". The doctor's choice while one of its conditions is
    still active, else the record's."""
    active = [c for c in active if c != "none"]
    row = db.scalars(select(MainChoice).where(MainChoice.patient_id == patient_id)
                     .order_by(MainChoice.created_at.desc())).first()
    note = None
    if row and row.codes:
        kept = [c for c in row.codes if c in active]
        if kept:
            return {"codes": kept, "by": row.by_doctor, "at": row.created_at.date().isoformat(), "note": None}
        note = "the doctor's choice is no longer active"
    codes, kind = from_record(assessment or {}, active)
    return {"codes": codes, "by": kind or "none", "at": None, "note": note}


def set_main(db: Session, patient_id: str, codes: list[str], doctor_id: str) -> None:
    """A doctor chooses the main condition(s); [] goes back to the record's."""
    for code in codes:
        c = db.get(Condition, code)
        if c is None or c.bucket != "supported" or code == "none":
            raise ValueError(f"{code} can't be a main condition")
    db.add(MainChoice(patient_id=patient_id, codes=list(dict.fromkeys(codes)), by_doctor=doctor_id))
    db.flush()


def by_doctor(main: dict) -> bool:
    return main["by"] not in (DOCTOR_RECORDED, HEALTH_HISTORY, "none")
```

### 3. The draft: `agent/draft.py`

Import: `from store import main_condition as main_store`.

**`why_parts()`**: new last argument `main: list[str] = ()`. Replace its body:

```python
    evidence, real, seen = e.get("benefit_by_code") or {}, set(codes) - {"none"}, {}
    for p in parts or []:
        code, text = p.condition.strip(), " ".join(p.text.split()).rstrip(".")
        if (code in real and code not in seen and text and len(text) <= WHY_PART_CHARS
                and not _CLAIMS.search(text) and _numbers(text) <= _numbers(evidence.get(code, "")) | set(known)
                and (code not in main or code in evidence)):  # fix 19: no AI part for a main condition without research
            text = text if text[:2].isupper() else text[0].lower() + text[1:]  # "BMI …" stays, "Builds …" -> "builds …"
            seen[code] = f"{labels.get(code, code)}: {text}"
        elif text:
            log.warning("Why part dropped for %s (%s): %r", e.get("activity_type"), code, text)
    # Fix 19: the main condition(s) first, always: the AI's checked part, else our research line,
    # else the fixed line (no research links this exercise to it).
    first = [seen.get(m) or (f"{labels.get(m, m)}: {evidence[m]}" if m in evidence
                             else NOT_AIMED.format(label=labels.get(m, m)))
             for m in main]
    return first + [text for code, text in seen.items() if code not in main]
```

Above it:

```python
NOT_AIMED = "{label}: safe for it, but not aimed at it"  # fix 19: no research line for the main condition
```

**`_why()`**: new last argument `main: list[str] = ()`, passed on:
`why_parts(e, parts, list(codes), labels or {}, known, main)`. Nothing else
changes there: with a main condition there is always a part, so the slot
line is only used when there is none.

**`_from_ai()`**: new last argument `main: list[str] = ()`, passed to
`_why(…, main=main)`.

**`_rules_whys()`**: new arguments `main: list[str] = (), labels: dict | None = None`;
call `_why(…, None, labels=labels, main=main)`. A rules draft then shows the
main condition's research line (or the fixed line) instead of the slot line.

**`build_draft()`**, after `ex_codes = …`:

```python
    # Fix 19: the main condition(s), first in every exercise's why
    main = main_store.choose(db, patient_id, assessment, ex_codes)
    labels = plan_store.condition_labels(db, ex_codes)
```

- `_from_ai(answer, allowed, known, ex_codes, labels, main["codes"])` and
  `_rules_whys(exercises, allowed, main["codes"], labels)`.
- `save()`: `main_condition=main`.
- `ask_ai(assessment, {**patient, "crossed": crossed, "main": main["codes"]}, …)`.
- In `why()`, the main line after the warnings:

```python
    main_line = main_text(main, names)
    ... [*warnings, main_line, *([provisional_short(provisional)] if provisional else []), *first]
```

with, next to `why_this_draft()`:

```python
_MAIN_BY = {main_store.DOCTOR_RECORDED: "recorded by a doctor", main_store.HEALTH_HISTORY: "from the health history"}


def main_text(main: dict, names: dict[str, str]) -> str:
    """The "Why this draft" line on the main condition(s) (fix 19)."""
    if not main["codes"]:
        return ("No main condition: nothing recorded by a doctor or in the health history"
                + (f" ({main['note']})" if main["note"] else "") + ". Choose one below, then Generate again.")
    what = ", ".join(short_name(names.get(c, c)) for c in main["codes"])
    by = _MAIN_BY.get(main["by"], "chosen by a doctor")
    return (f"Main condition{'s' if len(main['codes']) > 1 else ''}: {what} ({by}"
            + (f"; {main['note']}" if main["note"] else "") + "; you can change it below).")
```

**`patient_for_ai()`**: leave `main` out of `shared` (like `crossed`), and
mark it on the conditions:
`**({"main": True} if c["code"] in (patient.get("main") or []) else {})`.

**`agent/prompts.py`, `DRAFT`**: after the crossed-out sentence:

> A condition with main: true is what the plan is mostly for. For it, write
> a part only where the option has EVIDENCE for it (based on that EVIDENCE);
> otherwise write none for it: our code adds its line. In points, put the
> main condition's point first.

### 4. The endpoint and the buttons

`store/plans.py`, `condition_buttons()`: new argument `main: list[str] = ()`;
each condition gets `"main": code in main` and `"can_be_main": c.bucket ==
"supported" and not crossed.get(code)`.

`app/main.py`, `condition_buttons()`: work out
`main_store.choose(db, patient_id, a, [c for c in codes if c not in crossed])`
and pass `main=m["codes"]`; also return `"main": m` (for the line "from the
health history" etc.).

New endpoint, after `cross_condition()`:

```python
class MainIn(BaseModel):
    doctor_id: str = Field(min_length=1)
    codes: list[str]  # [] = back to the record's main conditions


@app.post("/patients/{patient_id}/main")
def choose_main(patient_id: str, body: MainIn):
    """The doctor chooses the patient's main condition(s) (fix 19). Used from the next draft."""
    with session() as db:
        try:
            main_store.set_main(db, patient_id, body.codes, body.doctor_id)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return {"ok": True}
```

`frontend/src/AgentPanel.jsx`, `ConditionButtons`: after the name, "★ Main"
and a "Not main" link when `c.main`; a "Make main" link when
`c.can_be_main && !c.main`. Both post the new list (the current mains plus
or minus this code) to `/patients/{id}/main`, then
`setCrossVersion((v) => v + 1)` as `toggleCross` does. README API table:
add the route.

### 5. Tests: new `backend/tests/test_main_condition.py`

- `source()`: `doctor recorded: "Asthma"` → doctor recorded; `health
  history: "hypertension"` → health history; `visit …, diagnosis: "Tinea"`
  → None; `BMI measured …` → None.
- `from_record()`: P1-like (BP from health history, obesity, tinea) →
  `["bp_controlled"]`, health history; P2-like → asthma, doctor recorded;
  BP and diabetes both doctor recorded → both; doctor-recorded asthma + BP
  from the health history only → asthma only; knee + tinea from visits →
  `[]`.
- `choose()`: no choice → the record's; the doctor's choice wins; a choice
  whose conditions are all crossed out → the record's, with the note; `[]`
  → the record's.
- `why_parts()` with `main=["bp_controlled"]`: walk with an AI BP part →
  the AI's part first; walk with no AI BP part → our research line first;
  single_leg_stand with an AI BP part → "BP: safe for it, but not aimed at
  it" (the AI part dropped); the other parts follow.
- `main_text()`: one, several, none, by a doctor.

### 6. On screen

1. P1: Generate again. Every why starts with "BP: …"; Standing on One Leg
   says "BP: safe for it, but not aimed at it"; "Main condition: BP above
   target (from the health history…)" in "Why this draft"; ★ Main on BP.
2. P1: Make main → Obesity (now BP and Obesity); Generate again: each why
   starts with BP then Weight; "chosen by a doctor". Not main on both → back
   to BP from the health history.
3. P2 → Asthma (recorded by a doctor); P5 → Diabetes.
4. 882c28d0: "No main condition: … Choose one below"; Make main → Knee;
   Generate again: every why starts with "Knee: …".

## Not in this fix

- The other conditions' parts (e.g. "Weight: …") are still AI text checked
  only for numbers and claim words; obesity has no research lines yet.
- Swapping exercises to suit the main condition: the plan's exercises don't
  change.
- The doctor chat doesn't know the main condition yet.

## Files

- New: `store/main_condition.py`, `tests/test_main_condition.py`.
- Changed: `store/models.py`, `store/seed.py` (`ADDED_COLUMNS`),
  `store/plans.py` (`condition_buttons`, `proposal_dict`),
  `agent/draft.py`, `agent/prompts.py`, `app/main.py`,
  `frontend/src/AgentPanel.jsx`, `README.md`, `DATA_FLOW.md` (sections 4a
  and 7).
