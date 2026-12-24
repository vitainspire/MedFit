"""Tables in the agent's store (schema agent_tmp).

Patients and doctors live in the clinic database; here they are just ids
(clinic patient.id and user.id), so there are no user tables.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from store.db import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# The portal (2026-12-09): there is no doctor selection. Any doctor enters a
# patient ID and gets the same screen, so the doctor columns below (doctor_id,
# by_doctor, reviewed_by, closed_by) hold this value for everything done there.
# Older rows keep the clinic doctor IDs they were saved with.
PORTAL = "portal"


# ── Reference data (data/*.csv merged with the reference DB, see store/seed.py) ─
# Rebuilt on every start, so nothing else may point at these rows by foreign key.

class Condition(Base):
    __tablename__ = "conditions"
    code: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(128))
    bucket: Mapped[str] = mapped_column(String(16))  # supported | refer
    display_order: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str] = mapped_column(Text, default="")
    # Fixed advice for the patient, added to every plan by code, never by the
    # AI (fix 02, 2026-11-20): two patients with one condition get the same lines.
    patient_advice: Mapped[str] = mapped_column(Text, default="")


class Exercise(Base):
    __tablename__ = "exercises"
    activity_type: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(128))
    prescription_type: Mapped[str] = mapped_column(String(16), default="reps")  # reps | hold | distance | time
    amount_unit: Mapped[str] = mapped_column(String(16))
    default_sets: Mapped[int] = mapped_column(Integer, default=1)
    default_amount: Mapped[float] = mapped_column(Float, default=1)
    max_sets: Mapped[int] = mapped_column(Integer, default=1)
    max_amount: Mapped[float] = mapped_column(Float, default=1)
    per_side: Mapped[bool] = mapped_column(Boolean, default=False)
    rest_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    progression_step: Mapped[float] = mapped_column(Float, default=1)
    priority_order: Mapped[int] = mapped_column(Integer, default=0)
    # The weekly plan (fix 14, 2026-11-20): how many days a week, and how hard
    # in plain words (data/activity_taxonomy.csv).
    days_per_week: Mapped[int] = mapped_column(Integer, default=3)
    effort: Mapped[str] = mapped_column(Text, default="")
    # Properties the reading rules (ReadingRule) select on
    exercise_type: Mapped[str] = mapped_column(String(16), default="")  # aerobic | strength | isometric | mobility | stretch | breathing | balance
    intensity: Mapped[str] = mapped_column(String(16), default="")  # light | moderate | vigorous
    breath_hold: Mapped[bool] = mapped_column(Boolean, default=False)  # people tend to hold their breath (straining or holding)
    position: Mapped[str] = mapped_column(String(16), default="")  # standing | chair | floor
    impact: Mapped[str] = mapped_column(String(8), default="")  # low | high
    body_part: Mapped[str] = mapped_column(String(8), default="")  # upper | lower | core (strength slots) | hand (hand patients only)
    # For the patient's plan page, from the reference DB
    instructions: Mapped[list] = mapped_column(JSON, default=list)  # steps, in order (reference DB, else our CSV)
    images: Mapped[list] = mapped_column(JSON, default=list)  # demo image URLs


class SafetyRule(Base):
    __tablename__ = "safety_rules"
    __table_args__ = (UniqueConstraint("condition_code", "activity_type"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    condition_code: Mapped[str] = mapped_column(ForeignKey("conditions.code"))
    activity_type: Mapped[str] = mapped_column(ForeignKey("exercises.activity_type"))
    verdict: Mapped[str] = mapped_column(String(8))  # safe | modify | avoid
    note: Mapped[str] = mapped_column(Text, default="")
    usefulness_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Why the exercise helps this condition, from our research (data/exercise_benefits.csv,
    # 2026-11-17); shown to the doctor as the exercise's "why". Empty: no evidence line.
    benefit: Mapped[str] = mapped_column(Text, default="")


class ReadingRule(Base):
    """What a patient's latest reading rules out (data/reading_rules.csv).
    A rule applies when any of its terms holds for the patient's latest
    reading of `metric` (e.g. "sys>=140 or dia>=90"); rules add up, so a
    higher band also gets the lower bands' rules.

    action: block (leave out exercises whose `field` is one of `values`) |
            allow_only (leave out every exercise whose `field` isn't one of
            `values`; no values leaves out everything)."""
    __tablename__ = "reading_rules"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    metric: Mapped[str] = mapped_column(String(16))  # bp | sugar | hb | spo2 | pulse
    band: Mapped[str] = mapped_column(String(32))
    when: Mapped[str] = mapped_column(String(64))  # as written in the CSV, e.g. "sys>=140 or dia>=90"
    terms: Mapped[list] = mapped_column(JSON, default=list)  # parsed: [[field, op, number], ...], any one applies
    action: Mapped[str] = mapped_column(String(16))
    field: Mapped[str] = mapped_column(String(32))  # an Exercise property, e.g. exercise_type, intensity
    values: Mapped[list] = mapped_column(JSON, default=list)
    note: Mapped[str] = mapped_column(Text, default="")  # "{reading}" is filled in, e.g. "150/95 on 2026-10-12", "310 mg/dL on 2026-10-12"


class ConditionAlias(Base):
    """How the clinic writes one of our conditions (data/condition_aliases.csv).

    source: long_term_condition (the clinic's condition list, exact name) |
            health_history (questionnaire key) | text (a phrase in a diagnosis
            or chief complaint, matched as whole words).
    code: one of our condition codes, or bp_any / diabetes_any / asthma_any,
    which the safety rules turn into controlled or not (BP and sugar from the
    recent vital flags; asthma from complaints, emergency visits and SpO2)."""
    __tablename__ = "condition_aliases"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(24))
    phrase: Mapped[str] = mapped_column(String(128))
    code: Mapped[str] = mapped_column(String(64))
    note: Mapped[str] = mapped_column(Text, default="")


class WarningComplaint(Base):
    """A chief complaint that sends the patient to a doctor
    (data/warning_complaints.csv), e.g. chest pain. stops=False: shown to the
    doctor as a concern only, e.g. leg pain (fix 10, 2026-11-20)."""
    __tablename__ = "warning_complaints"
    phrase: Mapped[str] = mapped_column(String(128), primary_key=True)
    label: Mapped[str] = mapped_column(String(64))
    stops: Mapped[bool] = mapped_column(Boolean, default=True)


class ConditionCard(Base):
    """A condition card (data/condition_cards.csv, fix 16): the reading a
    condition needs, and what to do when it is missing. codes: condition
    codes separated by "|"; needs: the reading (store.plans.READING_WINDOWS
    gives its window); counts_also: other readings that count instead, "|";
    if_missing: what to leave out while it is missing, "<exercise property>=
    <value>|<value>", several separated by ";" (e.g. intensity=vigorous;
    never an assumed reading);
    missing_note: what the doctor sees about it; ask: the first item of
    "Ask before approving"; advice: a
    line for the patient; stop_signs: complaint phrases, "|", that send the
    patient to a doctor while the reading is missing; stop_reason: the
    severe reason ({date}, {complaint}). keep, only_if: as AskQuestion's,
    for the card's question."""
    __tablename__ = "condition_cards"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codes: Mapped[str] = mapped_column(String(256))
    needs: Mapped[str] = mapped_column(String(16))
    counts_also: Mapped[str] = mapped_column(String(64), default="")
    if_missing: Mapped[str] = mapped_column(String(128), default="")
    missing_note: Mapped[str] = mapped_column(Text, default="")
    ask: Mapped[str] = mapped_column(Text, default="")
    advice: Mapped[str] = mapped_column(Text, default="")
    stop_signs: Mapped[str] = mapped_column(Text, default="")
    stop_reason: Mapped[str] = mapped_column(Text, default="")
    keep: Mapped[bool] = mapped_column(Boolean, default=False)
    only_if: Mapped[str] = mapped_column(String(128), default="")


class AskQuestion(Base):
    """A question the doctor should ask before approving a plan
    (data/ask_before_approving.csv, fix 11). who: "all", "age60",
    "women18_49", or condition codes separated by "|". keep (fix 17 A): a
    must-keep question, always shown in its own wording, never merged or
    dropped by the AI. only_if: shown only when the draft has an exercise
    with this property, "<property>=<value>|<value>" (e.g.
    activity_type=wall_pushup); empty: always."""
    __tablename__ = "ask_before_approving"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    who: Mapped[str] = mapped_column(String(256))
    question: Mapped[str] = mapped_column(Text)
    keep: Mapped[bool] = mapped_column(Boolean, default=False)
    only_if: Mapped[str] = mapped_column(String(128), default="")


class TimeWindow(Base):
    """How long a finding counts (data/time_windows.csv).

    what: a condition code, "any" (every condition found from a complaint) or
    "warning" (warning complaints). counts_from: diagnosis | complaint.
    days: empty means no limit."""
    __tablename__ = "time_windows"
    what: Mapped[str] = mapped_column(String(64), primary_key=True)
    counts_from: Mapped[str] = mapped_column(String(16), primary_key=True)
    days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str] = mapped_column(Text, default="")


# ── The agent's own data ────────────────────────────────────────────────────

class Assessment(Base):
    """One run of the assessment (agent/assess.py): what the rules and the AI
    found in the patient's record, and whether a doctor must write the plan."""
    __tablename__ = "assessments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36), index=True)
    doctor_id: Mapped[str] = mapped_column(String(36))  # who asked for it
    # The patient's age and sex when assessed (2026-12-09), so the review queue shows
    # them without calling the patient service for every patient in it.
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sex: Mapped[str | None] = mapped_column(String(16), nullable=True)
    bmi: Mapped[float | None] = mapped_column(Float, nullable=True)  # 2026-12-10: for the issue suggestions' BMI rules
    codes: Mapped[list] = mapped_column(JSON, default=list)  # final condition codes
    conditions: Mapped[list] = mapped_column(JSON, default=list)  # [{code, name, bucket, found_by, complaint_only, evidence}]
    severity: Mapped[str] = mapped_column(String(16))  # mild | moderate | severe
    severe_reasons: Mapped[list] = mapped_column(JSON, default=list)
    problem: Mapped[str] = mapped_column(Text, default="")
    body_area: Mapped[str] = mapped_column(Text, default="")
    concerns: Mapped[list] = mapped_column(JSON, default=list)
    missing: Mapped[list] = mapped_column(JSON, default=list)
    unmapped: Mapped[list] = mapped_column(JSON, default=list)  # clinic conditions with no alias
    warnings: Mapped[list] = mapped_column(JSON, default=list)  # warning complaints in recent visits
    ai_status: Mapped[str] = mapped_column(String(16))  # ok | failed
    ai_output: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # the AI's raw answer, for audit
    dropped: Mapped[list] = mapped_column(JSON, default=list)  # AI findings rejected by the checks, and why
    readings: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # latest readings used for the plan: {"bp": {sys, dia, date}, "sugar": {high, low, date}, "hb"|"spo2"|"pulse": {value, date}}
    model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Message(Base):
    """Every chat turn, as shown in the app. The agent's working memory is
    LangGraph's checkpointer (its own tables in this schema); this table is
    the readable record of what was said and what the agent decided."""
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[str] = mapped_column(String(128), index=True)  # store.chats (fix 18a)
    mode: Mapped[str] = mapped_column(String(16))  # patient | doctor
    patient_id: Mapped[str] = mapped_column(String(36), index=True)
    doctor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    role: Mapped[str] = mapped_column(String(16))  # user | assistant
    content: Mapped[str] = mapped_column(Text)
    meta: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # the agent's decision (assistant turns)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

class ChatThread(Base):
    """One chat between a doctor and the agent about one patient (fix 18a).
    A doctor can start a new chat and go back to any older one; nothing is
    deleted. The chat with the latest last_at is the one shown by default.
    thread_id is the key used by messages and LangGraph's checkpointer.
    store.chats"""
    __tablename__ = "chat_threads"
    __table_args__ = (Index("ix_chat_threads_doctor_patient", "doctor_id", "patient_id", "last_at"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[str] = mapped_column(String(128), unique=True)
    doctor_id: Mapped[str] = mapped_column(String(36))
    patient_id: Mapped[str] = mapped_column(String(36))
    title: Mapped[str] = mapped_column(Text, default="")  # the chat's first question, shortened
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)  # the latest message

class Case(Base):
    """Something the agent passed to a doctor. One open case per patient;
    later hand-offs add to it."""
    __tablename__ = "cases"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36), index=True)
    status: Mapped[str] = mapped_column(String(16), default="open")  # open | closed
    urgency: Mapped[str] = mapped_column(String(16), default="routine")  # emergency | priority | routine
    reason: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    triggers: Mapped[list] = mapped_column(JSON, default=list)
    closed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)  # doctor id
    close_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class CrossedCondition(Base):
    """Fix 17 F (2026-12-01): a doctor crossed out a patient's condition (no
    longer active: it stops counting when exercises are decided), or it was
    uncrossed (by a doctor, or 'auto' when a visit after the cross-out records
    it again). One row per action; the latest row per patient and code is the
    current state. Created by hand in Supabase on 2026-12-01 (same columns)."""
    __tablename__ = "crossed_conditions"
    __table_args__ = (Index("ix_crossed_conditions_patient", "patient_id", "code", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36))
    code: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(16))  # crossed | uncrossed
    by_doctor: Mapped[str] = mapped_column(String(36))  # doctor id, or 'auto'
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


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


class Plan(Base):
    """A plan the patient follows. Every row was approved by a doctor."""
    __tablename__ = "plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36), index=True)
    doctor_id: Mapped[str] = mapped_column(String(36))
    instructions: Mapped[str] = mapped_column(Text)
    exercises: Mapped[list] = mapped_column(JSON, default=list)  # [{activity_type, name, unit, sets, amount, notes}]
    conditions: Mapped[list] = mapped_column(JSON, default=list)  # condition codes it was made for
    # Fix 17 F: conditions crossed out when it was approved [{code, by, at}]
    crossed_out: Mapped[list | None] = mapped_column(JSON, nullable=True)
    proposal_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    # The portal (2026-12-09): the name the approving doctor typed, if any (no login, so not checked)
    reviewer_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class PlanProposal(Base):
    """A plan drafted for a doctor to review. Nothing here reaches the
    patient until a doctor approves it, which copies it into Plan.

    source: "ai" (the AI picked the exercises, agent.draft) | "rules" (built
    by store.plans, no AI: the AI failed or broke a rule) | "doctor" (a
    severe case, so the doctor writes it). The severity and its reasons are
    on the linked assessment."""
    __tablename__ = "plan_proposals"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36), index=True)
    assessment_id: Mapped[str | None] = mapped_column(ForeignKey("assessments.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(16))  # starter | update
    source: Mapped[str] = mapped_column(String(16))  # ai | rules | doctor
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending | approved | rejected | superseded
    instructions: Mapped[str] = mapped_column(Text)
    exercises: Mapped[list] = mapped_column(JSON, default=list)
    changes: Mapped[list] = mapped_column(JSON, default=list)  # [{activity_type, name, from, to, note}]
    reason: Mapped[str] = mapped_column(Text)  # why it was drafted, for the doctor
    # The full rule lines behind the reason (readings with dates, the doses line), folded on screen (fix 17 B)
    reason_details: Mapped[str] = mapped_column(Text, default="")
    crossed_out: Mapped[list | None] = mapped_column(JSON, nullable=True)  # fix 17 F: crossed out when drafted
    main_condition: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # fix 19: {codes, by, at, note}
    pipeline: Mapped[str] = mapped_column(String(16), default="balanced") # balanced | main (2026-12-22)
    conditions: Mapped[list] = mapped_column(JSON, default=list)
    patient_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    based_on_plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    approved_plan_id: Mapped[str | None] = mapped_column(ForeignKey("plans.id"), nullable=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(36), nullable=True)  # doctor id, or PORTAL
    # The portal (2026-12-09): the name the reviewing doctor typed, if any (no login, so not checked)
    reviewer_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    # "Ask before approving" (fix 11, 2026-11-20): the fixed questions for this
    # patient (data/ask_before_approving.csv) and the rules' own items.
    ask_first: Mapped[list] = mapped_column(JSON, default=list)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ExerciseLog(Base):
    """The patient's progress (2026-12-09): an exercise of their approved plan
    ticked as done on a day. One row per plan, exercise and day; unticking
    sets done to False. A new plan starts with no ticks. store.progress"""
    __tablename__ = "exercise_log"
    __table_args__ = (UniqueConstraint("plan_id", "activity_type", "day", name="uq_exercise_log_day"),
                      Index("ix_exercise_log_patient", "patient_id", "day"))
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36))
    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"))
    activity_type: Mapped[str] = mapped_column(String(64))
    day: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD, the patient's own date
    done: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)


class ExerciseIssue(Base):
    """A problem the patient reported with one exercise of their approved plan
    (2026-12-09), e.g. "knee pain after 5 repetitions". Shown to the doctor
    with the date, the exercise and the note; kept when the plan changes.
    store.progress"""
    __tablename__ = "exercise_issues"
    __table_args__ = (Index("ix_exercise_issues_patient", "patient_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36))
    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"))
    activity_type: Mapped[str] = mapped_column(String(64))
    exercise_name: Mapped[str] = mapped_column(String(128))  # as in the plan, so it still reads right later
    day: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD, the patient's own date
    note: Mapped[str] = mapped_column(Text)
    # The doctor marked it resolved (None: still open); they can undo it.
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # 2026-12-10: warning signs in the note (rules; the patient sees a fixed message) and the
    # suggested change for the doctor (agent/issue_advice.py). status: pending | done | failed
    warning: Mapped[list | None] = mapped_column(JSON, nullable=True)
    suggestion: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    suggestion_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class PlanEdit(Base):
    """A doctor changed the patient's current plan in place (2026-12-09): the
    plan keeps its id, so the patient's ticks carry on. Each edit keeps what
    the plan was before and after, and what changed. store.plans.edit_plan"""
    __tablename__ = "plan_edits"
    __table_args__ = (Index("ix_plan_edits_plan", "plan_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("plans.id"))
    patient_id: Mapped[str] = mapped_column(String(36))
    before: Mapped[dict] = mapped_column(JSON)  # {instructions, exercises}
    after: Mapped[dict] = mapped_column(JSON)  # {instructions, exercises}
    changes: Mapped[list] = mapped_column(JSON, default=list)  # [{activity_type, name, from, to, note}]
    by: Mapped[str] = mapped_column(String(36))  # PORTAL
    reviewer_name: Mapped[str | None] = mapped_column(String(100), nullable=True)  # typed, not checked
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ExerciseSwitch(Base):
    """A smart switch suggestion (fix 23, 2026-12-24): the doctor clicked ⇄ on an
    exercise and was offered `to_type` in its place. `used_in`: the plan it was
    saved in (an approved draft or an edited plan); None: not used. agent.switch"""
    __tablename__ = "exercise_switches"
    __table_args__ = (Index("ix_exercise_switches_patient", "patient_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(String(36))
    from_type: Mapped[str] = mapped_column(String(64))
    to_type: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(16))  # ai | rules
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    used_in: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
