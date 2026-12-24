"""Agent testbed API. No login: a doctor enters a patient ID and asks the agent
about them; a patient only sees the plan a doctor approved. The portal
(2026-12-09): no doctor is chosen, every doctor gets the same screen, and what
they do is saved as by store.models.PORTAL.

    uvicorn app.main:app --port 8001 --reload --reload-dir app --reload-dir agent --reload-dir store
"""
from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agent import issue_advice, switch
from agent.conditions import load_reference
from agent.draft import generate_plan
from agent.main import AgentUnavailable, close_memory, open_memory, prune_memory, run_turn
from app import patient_api
from app.config import settings
from app.db import fetch_one, pool
from app.clinic import NOT_FOUND, OutsideAges, in_age_range
from app.source import USING_API, clinic
from store import assessments as assessment_store
from store import cases as case_store
from store import chats as chat_store
from store import crossed as crossed_store
from store import main_condition as main_store
from store import messages as message_store
from store import plans as plan_store
from store import progress as progress_store
from store import schedule as schedule_store
from store.db import session
from store.models import PORTAL, Assessment, Case, ExerciseIssue, Plan, PlanProposal
from store.seed import init_store

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not USING_API:  # patient records from the clinic database (production)
        pool.open()
    init_store()  # the agent's own tables in the temporary database
    open_memory()  # the agent's conversation memory, also in the temporary database
    threading.Thread(target=prune_memory, name="prune-memory", daemon=True).start()  # bug #4: old copies, in the background
    yield
    close_memory()
    if not USING_API:
        pool.close(timeout=1)  # don't let a slow pooler hold up --reload


app = FastAPI(title="Agent testbed", version="0.1.0", lifespan=lifespan)
# Any localhost port is allowed: Vite moves to 5176, 5177... when 5175 is busy.
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                   allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+", allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])


# The patient API didn't answer. An unhandled error would be a bare 500
# without CORS headers, which the browser shows only as "Failed to fetch";
# this answer keeps them, so the page can say what happened.
@app.exception_handler(patient_api.PatientApiError)
def patient_api_down(_: Request, exc: patient_api.PatientApiError):
    logging.getLogger("patient_api").warning("Answered 503: %s", exc)
    return JSONResponse(status_code=503, content={
        "detail": "The patient service didn't answer. Please refresh the page."})


@app.get("/health")
def health():
    if USING_API:
        return {"status": "ok", "source": "api", "patient_api": "up" if patient_api.health() else "down"}
    return {"status": "ok", "source": "db",
            "clinic_db": fetch_one("SELECT current_setting('transaction_read_only') AS ro")}


@app.get("/doctors")
def list_doctors():
    return clinic.doctors()


@app.get("/patients")
def list_patients(doctor_id: str | None = None, search: str = "",
                  limit: int = Query(100, ge=1, le=500), min_visits: int = Query(1, ge=1, le=50)):
    # 1: a patient seen once is listed too (2026-12-08). The colleague's API
    # (CLINIC_SOURCE=api) still lists only 2+ visits: it has no setting for it.
    return clinic.patients(doctor_id, search, limit, min_visits)


@app.get("/patients/{patient_id}/doctors")
def patient_doctors(patient_id: str):
    """The doctors who saw this patient, so a doctor can be picked after the patient."""
    return clinic.patient_doctors(patient_id)


@app.get("/patients/{patient_id}/visits")
def visit_history(patient_id: str):
    """Every visit, newest first, for the doctor's visit-history picker.
    Screen only: the AI reads the latest visits from the context."""
    visits = clinic.visit_history(patient_id)
    if visits is None:
        raise HTTPException(404, NOT_FOUND)
    return visits


@app.get("/patients/{patient_id}/context")
def patient_context(patient_id: str):
    """The record on screen, at any age (2026-12-22). `outside_ages`: the
    message when the agent doesn't cover the patient's age (no plan, no chat), else None."""
    context = clinic.patient_context(patient_id, any_age=True)
    if context is None:
        raise HTTPException(404, NOT_FOUND)
    age = (context.get("patient") or {}).get("age")
    return {**context, "outside_ages": None if in_age_range(age) else str(OutsideAges(age))}


class ChatIn(BaseModel):
    patient_id: str
    message: str = Field(min_length=1, max_length=2000)
    thread_id: str | None = None  # fix 18a: which chat; none = the one used last


class NewChatIn(BaseModel):
    patient_id: str


def _check_chat(db, thread: str, patient_id: str) -> None:
    if not chat_store.belongs(db, thread, patient_id):
        raise HTTPException(404, "This chat isn't a chat about this patient.")


@app.post("/chat")
def chat(body: ChatIn):
    """A doctor asks the agent about the patient, in the given chat or else
    the one used last."""
    if body.thread_id:
        with session() as db:
            _check_chat(db, body.thread_id, body.patient_id)
    try:
        return run_turn(body.patient_id, body.message.strip(), body.thread_id or None)
    except AgentUnavailable as exc:
        raise HTTPException(503, str(exc))
    except OutsideAges as exc:  # 2026-12-22: the record exists, the age isn't covered
        raise HTTPException(422, str(exc))
    except ValueError as exc:  # unknown patient
        raise HTTPException(404, str(exc))


@app.get("/chat/history")
def chat_history(patient_id: str, thread_id: str | None = None):
    """A chat's messages, oldest first, so a reload shows it again: the given
    chat, else the one used last."""
    with session() as db:
        if thread_id:
            _check_chat(db, thread_id, patient_id)
        return message_store.history(db, thread_id or chat_store.current(db, patient_id))


@app.get("/chats")
def list_chats(patient_id: str):
    """Fix 18a: the chats about this patient (shared by every doctor), the one
    used last first: {thread_id, title, questions, started_at, last_at}."""
    with session() as db:
        return chat_store.list_chats(db, patient_id)


@app.post("/chats")
def new_chat(body: NewChatIn):
    """Fix 18a, "New chat": starts a chat that becomes the current one. If the
    current chat has no questions yet, that one is returned instead."""
    with session() as db:
        return chat_store.start(db, body.patient_id)


# ── The agent's own data: plans, drafts, cases (temporary database) ──────────

class AssessIn(BaseModel):
    # How far back readings count: the default, or older ones the doctor includes.
    reading_days: Literal[plan_store.READING_DAY_CHOICES] = plan_store.READING_DAYS


@app.post("/patients/{patient_id}/assess")
def assess(patient_id: str, body: AssessIn):
    """The doctor's "Generate plan": assess the patient (conditions, severity),
    then draft a plan for the doctor to review. Severe: a "doctor must write
    the plan" item with no exercises. Returns {assessment, draft}."""
    try:
        return generate_plan(patient_id, PORTAL, body.reading_days)
    except OutsideAges as exc:  # 2026-12-22: the record exists, the age isn't covered
        raise HTTPException(422, str(exc))
    except ValueError as exc:  # unknown patient
        raise HTTPException(404, str(exc))


@app.get("/patients/{patient_id}/assessment")
def latest_assessment(patient_id: str):
    with session() as db:
        return {"assessment": assessment_store.assessment_dict(assessment_store.latest(db, patient_id), full=True)}


@app.get("/patients/{patient_id}/plan")
def approved_plan(patient_id: str):
    """What the patient sees: the latest plan a doctor approved, nothing else
    (never a draft, the conditions or the assessment)."""
    with session() as db:
        plan = plan_store.latest_plan(db, patient_id)
        # Plans approved in the portal have no doctor ID: the page says "your doctor".
        doctor = clinic.doctor_name(plan.doctor_id) if plan and plan.doctor_id != PORTAL else None
        return {"plan": plan_store.patient_plan(db, plan, doctor)}


@app.get("/patients/{patient_id}/progress")
def plan_progress(patient_id: str, today: str | None = None):
    """The patient's ticks on their latest approved plan, for the last 7 days.
    `today`: the patient's own date (YYYY-MM-DD)."""
    with session() as db:
        plan = plan_store.latest_plan(db, patient_id)
        if plan is None:
            return {"progress": None}
        return {"progress": progress_store.progress(db, plan, progress_store.patient_today(today))}


class ProgressIn(BaseModel):
    plan_id: str
    activity_type: str
    day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    done: bool = True
    today: str | None = None  # the patient's own date


@app.post("/patients/{patient_id}/progress")
def mark_progress(patient_id: str, body: ProgressIn):
    """Tick (or untick) one exercise of the latest approved plan on one day."""
    with session() as db:
        plan = plan_store.latest_plan(db, patient_id)
        if plan is None:
            raise HTTPException(404, "No approved plan for this patient.")
        if plan.id != body.plan_id:
            raise HTTPException(409, "Your doctor has changed your plan. Please refresh the page.")
        today = progress_store.patient_today(body.today)
        try:
            progress_store.set_done(db, plan, body.activity_type, date.fromisoformat(body.day), today, body.done)
        except ValueError as e:  # ProgressError, or an impossible date like 2026-02-30
            raise HTTPException(400, str(e) if isinstance(e, progress_store.ProgressError) else "Not a real date.")
        return {"progress": progress_store.progress(db, plan, today)}


class IssueIn(BaseModel):
    plan_id: str
    activity_type: str
    note: str = Field(min_length=1, max_length=progress_store.ISSUE_LENGTH)
    today: str | None = None  # the patient's own date


@app.post("/patients/{patient_id}/issues", status_code=201)
def report_issue(patient_id: str, body: IssueIn, background: BackgroundTasks):
    """The patient reports a problem with one exercise of their latest plan.
    2026-12-10: warning signs in the note are found by the rules at once (the
    patient sees a fixed warning); the suggested change for the doctor is made
    after the answer is sent (one AI call), so the patient doesn't wait."""
    with session() as db:
        plan = plan_store.latest_plan(db, patient_id)
        if plan is None:
            raise HTTPException(404, "No approved plan for this patient.")
        if plan.id != body.plan_id:
            raise HTTPException(409, "Your doctor has changed your plan. Please refresh the page.")
        signs = issue_advice.warning_signs(load_reference(db), body.note)
        try:
            issue = progress_store.report_issue(db, plan, body.activity_type, body.note,
                                                progress_store.patient_today(body.today), warning=signs)
        except progress_store.ProgressError as e:
            raise HTTPException(400, str(e))
        out = {"issues": progress_store.issues(db, patient_id)}
    background.add_task(_suggest_issue, issue.id)
    return out


def _suggest_issue(issue_id: str) -> None:
    """The suggested change for one reported problem (after the patient's answer is sent)."""
    try:
        with session() as db:
            issue_advice.run(db, issue_id)
    except Exception:
        logging.getLogger(__name__).exception("Issue suggestion not saved for issue %s", issue_id)


@app.post("/patients/{patient_id}/issues/{issue_id}/suggest")
def suggest_issue(patient_id: str, issue_id: str):
    """Make the suggested change again (the doctor's "Suggest again", or a problem reported before 2026-12-10)."""
    with session() as db:
        issue = db.get(ExerciseIssue, issue_id)
        if issue is None or issue.patient_id != patient_id:
            raise HTTPException(404, "Problem not found for this patient.")
        issue_advice.run(db, issue_id)
        return {"issues": progress_store.issues(db, patient_id)}


@app.get("/patients/{patient_id}/issues")
def exercise_issues(patient_id: str):
    """Every problem the patient reported with an exercise, newest first (for the doctor and the patient)."""
    with session() as db:
        return {"issues": progress_store.issues(db, patient_id)}


class ResolveIn(BaseModel):
    resolved: bool = True


@app.post("/patients/{patient_id}/issues/{issue_id}/resolve")
def resolve_issue(patient_id: str, issue_id: str, body: ResolveIn):
    """The doctor marks a reported problem resolved (or open again)."""
    with session() as db:
        try:
            progress_store.set_resolved(db, patient_id, issue_id, body.resolved)
        except progress_store.ProgressError as e:
            raise HTTPException(404, str(e))
        return {"issues": progress_store.issues(db, patient_id)}


@app.post("/patients/{patient_id}/issues/{issue_id}/suggestion/dismiss")
def dismiss_suggestion(patient_id: str, issue_id: str):
    """The doctor dismisses the suggested change (the problem itself stays open until resolved)."""
    with session() as db:
        issue = db.get(ExerciseIssue, issue_id)
        if issue is None or issue.patient_id != patient_id or not issue.suggestion:
            raise HTTPException(404, "No suggestion for this problem.")
        issue.suggestion = {**issue.suggestion, "dismissed": True}  # a new dict, so the JSON change is saved
        db.flush()
        return {"issues": progress_store.issues(db, patient_id)}


@app.get("/patients/{patient_id}/agent")
def agent_data(patient_id: str):
    """The patient's approved plan, the draft waiting for a doctor (with the
    assessment behind it), and any open case."""
    with session() as db:
        pending = plan_store.pending_proposal(db, patient_id)
        assessment = db.get(Assessment, pending.assessment_id) if pending and pending.assessment_id else None
        plan = plan_store.latest_plan(db, patient_id)
        return {"plan": plan and {**plan_store.plan_dict(plan), "last_edit": plan_store.last_edit(db, plan)},
                "pending": plan_store.proposal_dict(pending, full=True),
                # 2026-12-22: the main-condition draft, next to the balanced one
                "pending_main": plan_store.proposal_dict(plan_store.pending_proposal(db, patient_id, "main"), full=True),
                "assessment": assessment_store.assessment_dict(assessment),
                "open_case": case_store.case_dict(case_store.open_case(db, patient_id))}


@app.get("/review-queue")
def review_queue():
    """Drafts waiting for review, every patient's, oldest first. Age and sex
    come from the assessment (saved when the plan was generated), so there is
    no call to the patient service for each patient in the queue."""
    with session() as db:
        return plan_store.review_queue(db)


@app.get("/review-summary")
def review_summary(doctor_id: str | None = None):
    """How doctors handled the drafts: approved as drafted, edited, rejected,
    and what they changed. With doctor_id, only that doctor's reviews."""
    with session() as db:
        return plan_store.review_summary(db, doctor_id)


def _assessment_of(db, patient_id: str | None) -> Assessment | None:
    """The assessment behind the patient's waiting draft, else their latest."""
    if not patient_id:
        return None
    pending = plan_store.pending_proposal(db, patient_id)
    a = db.get(Assessment, pending.assessment_id) if pending and pending.assessment_id else None
    return a or assessment_store.latest(db, patient_id)


def _readings_for(db, patient_id: str | None) -> dict:
    """The readings behind the patient's waiting draft (else their latest
    assessment), for the doctor's warnings."""
    a = _assessment_of(db, patient_id)
    return (a.readings or {}) if a else {}


def _crossed_for(db, patient_id: str | None) -> dict[str, dict]:
    """The patient's crossed-out conditions now (fix 17 F)."""
    if not patient_id:
        return {}
    return crossed_store.state(db, patient_id, assessment_store.assessment_dict(_assessment_of(db, patient_id)))


@app.get("/exercises")
def exercises(conditions: str = "", patient_id: str | None = None):
    """All exercises for the doctor's picker, with what the safety grid says
    for these conditions (comma-separated codes), and what the patient's
    readings rule out. A crossed-out condition doesn't count (fix 17 F);
    its missing-reading card still does."""
    codes = [c for c in conditions.split(",") if c.strip()]
    with session() as db:
        active = crossed_store.active(codes, _crossed_for(db, patient_id)) if codes else codes
        return plan_store.exercise_catalog(db, active, _readings_for(db, patient_id), card_codes=codes)


@app.get("/patients/{patient_id}/conditions")
def condition_buttons(patient_id: str, conditions: str = ""):
    """The doctor's condition buttons (fix 17 F): per condition, what the grid
    leaves out, whether it can be crossed out and its state; and what the
    readings leave out (can't be crossed out)."""
    codes = [c for c in conditions.split(",") if c.strip()]
    with session() as db:
        a = assessment_store.assessment_dict(_assessment_of(db, patient_id))
        names = {c["code"]: c["name"] for c in (a or {}).get("conditions") or [] if c.get("name")}
        crossed = crossed_store.state(db, patient_id, a)
        main = main_store.choose(db, patient_id, a, [c for c in codes if c not in crossed])  # fix 19
        out = plan_store.condition_buttons(db, codes, names, crossed, crossed_store.recently_back(db, patient_id, a),
                                           _readings_for(db, patient_id), main=main["codes"])
        return {**out, "main": main}


class CrossIn(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    crossed: bool  # true: cross out (no longer active); false: uncross


@app.post("/patients/{patient_id}/crossed")
def cross_condition(patient_id: str, body: CrossIn):
    """Cross out or uncross one of the patient's conditions (fix 17 F). Saved
    in the temp DB, one row per action; it lasts until uncrossed, by a
    doctor or when a later visit records the condition again."""
    with session() as db:
        try:
            crossed_store.set_crossed(db, patient_id, body.code, PORTAL, body.crossed)
        except ValueError as exc:  # a "refer" condition: a doctor must write the plan
            raise HTTPException(422, str(exc))
        return {"crossed": crossed_store.snapshot(_crossed_for(db, patient_id))}


class MainIn(BaseModel):
    codes: list[str]  # [] = back to the record's main conditions


@app.post("/patients/{patient_id}/main")
def choose_main(patient_id: str, body: MainIn):
    """The doctor chooses the patient's main condition(s) (fix 19): first in
    every exercise's why, from the next draft. [] goes back to the record's
    (doctor recorded, else health history). Saved in main_conditions, one row
    per action."""
    with session() as db:
        try:
            main_store.set_main(db, patient_id, body.codes, PORTAL)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return {"ok": True}


class ExerciseIn(BaseModel):
    activity_type: str
    sets: int = Field(ge=1, le=50)
    amount: float = Field(gt=0, le=1000)
    notes: str = Field(default="", max_length=500)
    days_per_week: int | None = Field(default=None, ge=1, le=7)  # the weekly plan (fix 14); None: the exercise's default
    switch_id: str | None = Field(default=None, max_length=36)  # fix 23: taken from a smart switch suggestion


class CheckIn(BaseModel):
    conditions: list[str]
    exercises: list[ExerciseIn]
    patient_id: str | None = None  # for the readings behind the draft


@app.post("/plans/check")
def check_plan(body: CheckIn):
    """Small warnings for a doctor's edit, per exercise. They never block."""
    with session() as db:
        active = crossed_store.active(body.conditions, _crossed_for(db, body.patient_id)) if body.conditions else []
        exercises = [e.model_dump() for e in body.exercises]
        return {"warnings": plan_store.doctor_warnings(db, exercises, active,
                                                       _readings_for(db, body.patient_id), card_codes=body.conditions),
                # 2026-12-10: the weekly timetable of the edit, {activity_type: [plan days 1..7]}
                "schedule": schedule_store.schedule_for(db, exercises)}


class ReviewIn(BaseModel):
    # The portal: no login, so the doctor may type their name (optional, not checked).
    reviewer_name: str | None = Field(default=None, max_length=100)
    instructions: str | None = Field(default=None, max_length=4000)
    exercises: list[ExerciseIn] | None = None  # the doctor's edit; None keeps the draft's
    note: str | None = Field(default=None, max_length=1000)


def _name(body: ReviewIn) -> str | None:
    """The name the doctor typed, on one line; None if left empty."""
    return " ".join((body.reviewer_name or "").split()) or None


def _pending(db, proposal_id: str) -> PlanProposal:
    p = db.get(PlanProposal, proposal_id)
    if p is None:
        raise HTTPException(404, "Draft not found")
    if p.status != "pending":
        raise HTTPException(409, f"Draft is already {p.status}")
    return p


@app.post("/proposals/{proposal_id}/approve", status_code=201)
def approve_proposal(proposal_id: str, body: ReviewIn):
    with session() as db:
        p = _pending(db, proposal_id)
        instructions = (body.instructions or "").strip() or p.instructions
        if not instructions:
            raise HTTPException(422, "This draft has no plan in it: write the instructions")
        exercises = None
        if body.exercises is not None:  # the doctor has the final say: only input errors are refused
            try:
                exercises = plan_store.doctor_exercises(db, [e.model_dump() for e in body.exercises])
            except ValueError as exc:
                raise HTTPException(422, str(exc))
        plan = plan_store.approve(db, p, PORTAL, instructions, exercises, body.note,
                                  crossed_store.snapshot(_crossed_for(db, p.patient_id)), _name(body))
        switch.mark_used(db, [e.switch_id for e in body.exercises or []], plan.id)
        return {"plan": plan_store.plan_dict(plan)}


@app.post("/proposals/{proposal_id}/reject")
def reject_proposal(proposal_id: str, body: ReviewIn):
    if not (body.note or "").strip():
        raise HTTPException(422, "Give a reason for rejecting")
    with session() as db:
        p = _pending(db, proposal_id)
        plan_store.reject(p, PORTAL, body.note.strip(), _name(body))
        return {"status": p.status}


class PlanEditIn(BaseModel):
    reviewer_name: str | None = Field(default=None, max_length=100)
    instructions: str = Field(min_length=1, max_length=4000)
    exercises: list[ExerciseIn]


@app.post("/plans/{plan_id}/edit")
def edit_plan(plan_id: str, body: PlanEditIn):
    """The doctor changes the patient's current plan in place (2026-12-09).
    Like approving a draft, only input errors are refused; the grid only warns."""
    with session() as db:
        plan = db.get(Plan, plan_id)
        if plan is None:
            raise HTTPException(404, "Plan not found")
        if plan_store.latest_plan(db, plan.patient_id).id != plan.id:
            raise HTTPException(409, "This is no longer the patient's current plan. Reload the page.")
        instructions = body.instructions.strip()
        if not instructions:
            raise HTTPException(422, "Write the instructions for the patient")
        try:
            exercises = plan_store.doctor_exercises(db, [e.model_dump() for e in body.exercises])
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        name = " ".join((body.reviewer_name or "").split()) or None
        edit = plan_store.edit_plan(db, plan, instructions, exercises, PORTAL, name)
        switched = switch.mark_used(db, [e.switch_id for e in body.exercises], plan.id)
        if edit and switched:  # fix 23: say which added exercise was a smart switch, and for what
            edit.changes = [{**c, "note": f"Smart switch for {switched[c['activity_type']]}"}
                            if c["note"] == "Added" and c["activity_type"] in switched else c for c in edit.changes]
        return {"plan": {**plan_store.plan_dict(plan), "last_edit": plan_store.last_edit(db, plan)}}


class SwitchIn(BaseModel):
    activity_type: str = Field(min_length=1, max_length=64)  # the exercise to switch out
    exercises: list[str] = Field(default_factory=list, max_length=30)  # the activity_types in the editor now
    conditions: list[str] = Field(default_factory=list, max_length=30)  # the draft's or plan's conditions
    skip: list[str] = Field(default_factory=list, max_length=60)  # already suggested: "Show another"
    pipeline: Literal["balanced", "main"] | None = None  # the draft's; None: the current plan's draft's


@app.post("/patients/{patient_id}/switch")
def smart_switch(patient_id: str, body: SwitchIn):
    """Fix 23: a better alternative for one exercise in the doctor's editor. Rules
    list the options, the AI picks the first suggestion, "Show another" walks the
    rest by the rules. Nothing changes until the doctor saves."""
    with session() as db:
        try:
            return switch.suggest(db, patient_id, body.activity_type, body.exercises, body.conditions, body.skip,
                                  pipeline=body.pipeline)
        except ValueError as exc:
            raise HTTPException(422, str(exc))


@app.post("/cases/{case_id}/close")
def close_case(case_id: str, body: ReviewIn):
    with session() as db:
        case = db.get(Case, case_id)
        if case is None:
            raise HTTPException(404, "Case not found")
        case_store.close_case(case, PORTAL, (body.note or "").strip() or None)
        return {"status": case.status}
