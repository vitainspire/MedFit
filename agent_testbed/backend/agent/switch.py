"""Smart switch (fix 23, 2026-12-24): a better alternative for one exercise.

The doctor clicks ⇄ on an exercise in a draft or in the current plan. Rules
first, the AI second, the doctor decides:

1. Rules, no AI: the exercises the patient is allowed (plan_store.candidates():
   the safety grid, age band, BMI, readings, crossed-out conditions), minus
   those already in the plan and those already shown. Ranked: the same place
   in the plan first (leg strength stays leg strength), then research lines
   for the main condition(s), then "safe" before "modify", then usefulness.
   Holds and walking-type exercises only replace their own kind.
   The main-condition plan (pipeline "main", 2026-12-24) keeps its own rule
   (plan_store.main_only_plan()): only exercises with a research line for a
   main condition, no holds; the more main conditions covered, the earlier,
   then the same place, then usefulness; a walking-type option only when no
   other exercise of the plan is walking-type. A plan approved from a main draft
   keeps it in the plan editor.
2. The AI (first suggestion only) picks one of the best OPTIONS with a short
   reason. "Show another" (`skip` not empty) takes the next one by the rules,
   with no AI call.
3. Code checks the answer: the pick must be one of the options; a number in
   the reason we didn't give is made up (as fix 21). Wrong or failed → the
   rules' first option.

The dose is the new exercise's own starting dose for this patient (age band).
Nothing changes until the doctor saves. Every suggestion is kept in
exercise_switches; the ones the doctor saved are marked with the plan.
"""
from __future__ import annotations

import json
import logging
from typing import Callable

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from agent.draft import _numbers
from agent.llm import MODEL, ask_structured
from agent.prompts import SWITCH
from store import assessments as assessment_store
from store import crossed as crossed_store
from store import main_condition as main_store
from store import plans as plan_store
from store.models import Assessment, Exercise, ExerciseSwitch, PlanProposal

log = logging.getLogger(__name__)

OPTIONS = 5  # the AI chooses among the best few
PLACE_NAMES = {"walking": "walking", "hand": "hand", "shoulder": "shoulder", "foot": "foot",
               "mobility": "mobility", "stretch": "stretch", "isometric": "hold"}
OWN_KIND_ONLY = ("walking", "isometric")  # never offered for another exercise, nor replaced by another kind


class AISwitch(BaseModel):
    replacement: str = Field(description="activity_type of one of options")
    reason: str = Field(description="One or two short sentences for the doctor")


def place(e: dict) -> str:
    """The exercise's place in a plan: a slot of plan_store.SLOTS, walking,
    a body part's own (hand, shoulder, foot), else its type."""
    if e.get("exercise_type") == "aerobic":
        return "walking"
    if plan_store.targeted(e.get("body_part")):
        return e["body_part"]
    for name, fits in plan_store.SLOTS:
        if fits(e):
            return name
    return e.get("exercise_type") or ""


def rank_options(allowed: list[dict], current: dict, in_plan: set[str], skip: set[str],
                 main: list[str], pipeline: str = "balanced", walking_in_plan: bool = False) -> list[dict]:
    """Every allowed exercise the doctor could switch to, best first. `walking_in_plan`:
    another exercise of the plan is walking-type, so no second one is offered."""
    here = place(current)
    main = set(main) - {"none"}
    missed = lambda e: len(main - set(e.get("benefit_by_code") or {}))
    pool = [e for e in allowed if e["activity_type"] not in in_plan | skip | {current["activity_type"]}]
    if pipeline == "main" and main:  # as main_only_plan(): a research line for a main condition, no holds
        pool = [e for e in pool if missed(e) < len(main) and e["exercise_type"] not in plan_store.MAIN_ONLY_SKIP
                and not (walking_in_plan and place(e) == "walking")]
        return sorted(pool, key=lambda e: (missed(e), place(e) != here, e["verdict"] == "modify", e["rank"]))
    pool = [e for e in pool if place(e) not in OWN_KIND_ONLY or place(e) == here]
    return sorted(pool, key=lambda e: (place(e) != here, missed(e), e["verdict"] == "modify", e["rank"]))


def _entry(e: dict) -> dict:
    return {"activity_type": e["activity_type"], "name": e["name"], "unit": e["unit"], "sets": e["sets"],
            "amount": e["amount"], "notes": e["notes"] if e["verdict"] == "modify" else "",
            "days_per_week": e["days_per_week"]}


def _dose(e: dict) -> str:
    return f"{e['sets']} × {e['amount']:g} {e['unit'] or ''}".strip()


def _rules_reason(o: dict, current_name: str, here: str, main: list[str], labels: dict[str, str]) -> str:
    where = PLACE_NAMES.get(here, here)
    first = (f"Same place in the plan as {current_name} ({where})" if place(o) == here
             else f"No other {where} exercise is allowed for this patient; the best-ranked other one")
    code = next((c for c in main if c in (o.get("benefit_by_code") or {})), None)
    line = f"{labels.get(code, code)}: {o['benefit_by_code'][code]}" if code else (o.get("benefits") or [None])[0]
    care = " With care: " + o["notes"] if o["verdict"] == "modify" and o["notes"] else ""
    return f"{first}." + (f" {line}" if line else " Allowed by our rules for this patient.") + care


def suggest(db: Session, patient_id: str, activity_type: str, plan_types: list[str], codes: list[str],
            skip: list[str] = (), ask_ai: Callable[[dict], AISwitch] | None = None,
            pipeline: str | None = None) -> dict:
    """The suggestion for one exercise (saved in exercise_switches; returned with its id).
    `pipeline`: "balanced" or "main" (the draft's); None: the current plan's draft's."""
    ask_ai = ask_ai or _ask_ai
    a = _assessment(db, patient_id)
    assessment = assessment_store.assessment_dict(a)
    codes = list(codes or (a.codes if a else [])) or ["none"]
    crossed = crossed_store.state(db, patient_id, assessment)
    ex_codes = [c for c in crossed_store.active(codes, crossed) if c != "none"] or ["none"]
    age, bmi = (a.age, a.bmi) if a else (None, None)
    allowed, _ = plan_store.candidates(db, ex_codes, age, bmi, (a.readings or {}) if a else {}, card_codes=codes)
    main = main_store.choose(db, patient_id, assessment, ex_codes)["codes"]
    labels = plan_store.condition_labels(db, ex_codes)

    ex = db.get(Exercise, activity_type)
    if ex is None:
        raise ValueError(f"Unknown exercise: {activity_type}")
    current = next((e for e in allowed if e["activity_type"] == activity_type), None) or {
        "activity_type": activity_type, "name": ex.display_name, "exercise_type": ex.exercise_type,
        "body_part": ex.body_part or ""}
    here = place(current)
    pipeline = pipeline or plan_pipeline(db, patient_id)
    main_plan = pipeline == "main" and bool(main)
    types = {e.activity_type: e.exercise_type for e in db.scalars(select(Exercise))}
    walking_in_plan = any(types.get(k) == "aerobic" for k in plan_types if k != activity_type)
    ranked = rank_options(allowed, current, set(plan_types), set(skip), main, pipeline, walking_in_plan)
    base = {"from": {"activity_type": activity_type, "name": ex.display_name}, "place": PLACE_NAMES.get(here, here),
            "pipeline": "main" if main_plan else "balanced"}
    if not ranked:
        why = (f"No other exercise our research links to the main condition "
               f"({', '.join(labels.get(c, c) for c in main)}) fits our rules for this patient."
               if main_plan else f"No other exercise fits our rules for this patient in place of {ex.display_name}.")
        return {**base, "status": "none", "options_left": 0, "reason": why}
    options = ranked[:OPTIONS]

    def result(o: dict, source: str, reason: str) -> dict:
        row = ExerciseSwitch(patient_id=patient_id, from_type=activity_type, to_type=o["activity_type"],
                             reason=reason, source=source, model=MODEL if source == "ai" else None)
        db.add(row)
        db.flush()
        return {**base, "status": "ok", "source": source, "switch_id": row.id, "exercise": _entry(o),
                "reason": reason, "same_place": place(o) == here, "options_left": len(ranked) - 1,
                # for the doctor's card: the main conditions our research links it to, and any caution
                "highlights": {"new_place": PLACE_NAMES.get(place(o), place(o)),
                               "research_for": [labels.get(c, c) for c in main
                                                if c in (o.get("benefit_by_code") or {})],
                               "with_care": o["notes"] if o["verdict"] == "modify" else ""}}

    def rules() -> dict:
        return result(options[0], "rules", _rules_reason(options[0], ex.display_name, here, main, labels))

    if skip:  # "Show another": the rules' next, no AI call
        return rules()
    about = {
        "patient": {"age": age, "sex": a.sex if a else None,
                    "conditions": [labels.get(c, c) for c in ex_codes if c != "none"],
                    "main_condition": [labels.get(c, c) for c in main]},
        "plan_kind": ("main-condition plan: only exercises our research links to the main condition"
                      if main_plan else "balanced plan: walking, strength, balance or the main condition, breathing"),
        "plan": [n for n in plan_types if n != activity_type],
        "switch_out": {"name": ex.display_name, "type": ex.exercise_type, "place": PLACE_NAMES.get(here, here)},
        "options": [{"activity_type": o["activity_type"], "name": o["name"], "type": o["exercise_type"],
                     "place": PLACE_NAMES.get(place(o), place(o)), "same_place": place(o) == here,
                     "dose": _dose(o), "with_care": o["notes"] if o["verdict"] == "modify" else "",
                     "research": o["benefits"]} for o in options],
    }
    names = {e.activity_type: e.display_name for e in db.scalars(select(Exercise))}
    about["plan"] = [names.get(n, n) for n in about["plan"]]
    try:
        answer = ask_ai(about)
    except Exception as exc:  # the rules' suggestion stands on its own
        log.error("Smart switch AI call failed for %s / %s: %s", patient_id, activity_type, exc)
        return rules()
    by_type = {o["activity_type"]: o for o in options}
    if answer.replacement not in by_type:
        log.warning("Smart switch AI picked %r, not an option: rules used", answer.replacement)
        return rules()
    pick = by_type[answer.replacement]
    reason = " ".join(answer.reason.split())[:400]
    if not reason or _numbers(reason) - _numbers(json.dumps(about, ensure_ascii=False, default=str)):
        reason = _rules_reason(pick, ex.display_name, here, main, labels)
    return result(pick, "ai", reason)


def mark_used(db: Session, switch_ids: list[str], plan_id: str) -> dict[str, str]:
    """The suggestions the doctor saved, in an approved draft or an edited plan:
    marked with the plan. Returns {new activity_type: the name it replaced}."""
    ids = [i for i in switch_ids if i]
    if not ids:
        return {}
    names = {e.activity_type: e.display_name for e in db.scalars(select(Exercise))}
    out = {}
    for row in db.scalars(select(ExerciseSwitch).where(ExerciseSwitch.id.in_(ids))):
        row.used_in = plan_id
        out[row.to_type] = names.get(row.from_type, row.from_type)
    return out


def plan_pipeline(db: Session, patient_id: str) -> str:
    """The draft the patient's current plan was approved from: "balanced" or "main"."""
    plan = plan_store.latest_plan(db, patient_id)
    proposal = db.get(PlanProposal, plan.proposal_id) if plan and plan.proposal_id else None
    return (proposal.pipeline if proposal else None) or "balanced"


def _assessment(db: Session, patient_id: str) -> Assessment | None:
    """The assessment behind the waiting draft, else the latest (as app.main)."""
    pending = plan_store.pending_proposal(db, patient_id)
    a = db.get(Assessment, pending.assessment_id) if pending and pending.assessment_id else None
    return a or assessment_store.latest(db, patient_id)


def _ask_ai(about: dict) -> AISwitch:
    return ask_structured(SWITCH, json.dumps(about, ensure_ascii=False, default=str), AISwitch)
