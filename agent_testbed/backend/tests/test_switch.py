"""Smart switch (fix 23): rules list the options, the AI picks one, code checks it."""
import pytest

from agent import switch
from agent.switch import AISwitch, place
from store import main_condition, plans
from store.models import Assessment, ExerciseSwitch, PlanProposal

BP = {"bp": {"sys": 128.0, "dia": 82.0, "date": "2026-12-01"}}
PLAN = ["walk", "sit_to_stand", "wall_pushup", "single_leg_stand", "slow_breathing"]


def setup(db, codes=("bp_controlled",), age=50, bmi=25.0):
    db.add(Assessment(patient_id="p1", doctor_id="portal", codes=list(codes), conditions=[], severity="moderate",
                      ai_status="ok", age=age, sex="M", bmi=bmi, readings=BP))
    db.flush()


def allowed(db, codes=("bp_controlled",), age=50, bmi=25.0):
    return {e["activity_type"]: e for e in plans.candidates(db, list(codes), age, bmi, BP)[0]}


def never(_about):
    raise AssertionError("the AI must not be called")


def run(db, kind="sit_to_stand", plan=PLAN, skip=(), ai=None, codes=("bp_controlled",), pipeline=None):
    return switch.suggest(db, "p1", kind, list(plan), list(codes), list(skip), ai or never, pipeline)


def first_option(about):
    return AISwitch(replacement=about["options"][0]["activity_type"], reason="Same job, gentler on the knees.")


def test_the_suggestion_is_allowed_and_not_already_in_the_plan(db):
    setup(db)
    out = run(db, ai=first_option)
    assert out["status"] == "ok" and out["source"] == "ai"
    assert out["exercise"]["activity_type"] in allowed(db)
    assert out["exercise"]["activity_type"] not in PLAN


def test_the_same_place_comes_first(db):
    setup(db)
    seen = {}

    def ai(about):
        seen.update(about)
        return first_option(about)

    out = run(db, ai=ai)
    assert out["same_place"] and out["place"] == "leg strength"
    assert seen["options"][0]["same_place"]
    places = [o["same_place"] for o in seen["options"]]
    assert places == sorted(places, reverse=True)  # same place before any other


def test_the_dose_is_the_new_exercises_own_starting_dose(db):
    setup(db)
    out = run(db, ai=first_option)
    e = allowed(db)[out["exercise"]["activity_type"]]
    assert (out["exercise"]["sets"], out["exercise"]["amount"]) == (e["sets"], e["amount"])


def test_a_pick_that_isnt_an_option_falls_back_to_the_rules(db):
    setup(db)
    out = run(db, ai=lambda about: AISwitch(replacement="running", reason="Faster."))
    assert out["source"] == "rules" and out["exercise"]["activity_type"] != "running"


def test_when_the_ai_fails_the_rules_suggest(db):
    setup(db)

    def broken(_about):
        raise RuntimeError("down")

    out = run(db, ai=broken)
    assert out["status"] == "ok" and out["source"] == "rules"
    assert out["reason"].startswith("Same place in the plan as Sit to Stand")


def test_a_made_up_number_in_the_reason_is_dropped(db):
    setup(db)
    out = run(db, ai=lambda about: AISwitch(replacement=about["options"][0]["activity_type"],
                                            reason="Lowers BP by 37 mmHg."))
    assert "37" not in out["reason"] and out["source"] == "ai"


def test_show_another_uses_the_rules_and_skips_what_was_shown(db):
    setup(db)
    one = run(db, ai=first_option)
    two = run(db, skip=[one["exercise"]["activity_type"]])  # never: no AI call
    assert two["source"] == "rules"
    assert two["exercise"]["activity_type"] != one["exercise"]["activity_type"]
    assert two["options_left"] == one["options_left"] - 1


def test_when_nothing_is_left_it_says_so(db):
    setup(db)
    skip, out = [], {"status": "ok"}
    for _ in range(80):
        out = run(db, skip=skip) if skip else run(db, ai=first_option)
        if out["status"] == "none":
            break
        skip.append(out["exercise"]["activity_type"])
    assert out["status"] == "none" and out["options_left"] == 0 and "No other exercise" in out["reason"]


def test_walking_and_holds_only_replace_their_own_kind(db):
    setup(db)
    seen = {}

    def ai(about):
        seen.update(about)
        return first_option(about)

    run(db, ai=ai)  # Sit to Stand: no walking-type or hold among the options
    assert all(o["place"] not in ("walking", "hold") for o in seen["options"])
    out = run(db, kind="walk", ai=first_option)
    if out["status"] == "ok":
        assert place(allowed(db)[out["exercise"]["activity_type"]]) == "walking"


def test_an_exercise_not_allowed_can_still_be_switched(db):
    setup(db)  # the doctor added one the rules don't allow: switching it gives an allowed one
    out = run(db, kind="running", plan=PLAN + ["running"], ai=first_option)
    assert out["exercise"]["activity_type"] in allowed(db)


def test_every_suggestion_is_kept_and_marked_when_saved(db):
    setup(db)
    out = run(db, ai=first_option)
    row = db.get(ExerciseSwitch, out["switch_id"])
    assert row.from_type == "sit_to_stand" and row.used_in is None and row.source == "ai"
    assert switch.mark_used(db, [out["switch_id"], None], "plan-1") == {out["exercise"]["activity_type"]: "Sit to Stand"}
    assert row.used_in == "plan-1"


def test_an_unknown_exercise_is_refused(db):
    setup(db)
    with pytest.raises(ValueError):
        run(db, kind="flying")


# ── The main-condition plan (2026-12-24) ────────────────────────────────────

def main_setup(db):
    setup(db)
    main_condition.set_main(db, "p1", ["bp_controlled"], "portal")


def walk_all(db, pipeline, kind="sit_to_stand"):
    """Every suggestion in order, until none is left; and the last answer."""
    skip, seen = [], []
    while True:
        out = run(db, kind=kind, skip=skip, pipeline=pipeline) if skip else run(db, kind=kind, ai=first_option,
                                                                                 pipeline=pipeline)
        if out["status"] == "none":
            return seen, out
        seen.append(out["exercise"]["activity_type"])
        skip.append(seen[-1])


def test_the_main_plan_only_offers_exercises_linked_to_the_main_condition(db):
    main_setup(db)
    ok = allowed(db)
    seen, last = walk_all(db, "main")
    assert seen and all("bp_controlled" in ok[k]["benefit_by_code"] for k in seen)
    assert all(ok[k]["exercise_type"] != "isometric" for k in seen)
    assert last["pipeline"] == "main" and "main condition" in last["reason"] and "BP" in last["reason"]


def test_the_two_plans_follow_their_own_rules(db):
    main_setup(db)
    ok = allowed(db)
    main_seen, _ = walk_all(db, "main")
    balanced_seen, last = walk_all(db, "balanced")
    assert last["pipeline"] == "balanced"
    # the balanced plan offers exercises with no BP line; the main plan never does
    assert any("bp_controlled" not in ok[k]["benefit_by_code"] for k in balanced_seen)
    # walking-type: only for walking in the balanced plan
    assert all(place(ok[k]) != "walking" for k in balanced_seen)
    assert main_seen[0] in balanced_seen[:3]  # same place first in both


def test_the_main_plan_ranks_more_main_conditions_first(db):
    setup(db, codes=("bp_controlled", "diabetes_controlled"))
    main_condition.set_main(db, "p1", ["bp_controlled", "diabetes_controlled"], "portal")
    ok = allowed(db, codes=("bp_controlled", "diabetes_controlled"))
    both = lambda k: {"bp_controlled", "diabetes_controlled"} <= set(ok[k]["benefit_by_code"])
    seen, _ = walk_all_codes(db)
    flags = [both(k) for k in seen]
    assert flags == sorted(flags, reverse=True)  # every "both" before any "one"


def walk_all_codes(db):
    codes = ("bp_controlled", "diabetes_controlled")
    skip, seen = [], []
    while True:
        out = run(db, skip=skip or ["x"], codes=codes, pipeline="main")
        if out["status"] == "none":
            return seen, out
        seen.append(out["exercise"]["activity_type"])
        skip.append(seen[-1])


def test_with_no_main_condition_the_main_plan_switches_like_the_balanced(db):
    setup(db)  # no main condition chosen or recorded
    assert run(db, ai=first_option, pipeline="main")["pipeline"] == "balanced"


def test_the_plan_editor_uses_the_draft_the_plan_came_from(db):
    main_setup(db)
    p = PlanProposal(patient_id="p1", kind="starter", source="ai", instructions="draft", exercises=[],
                     reason="", conditions=["bp_controlled"], pipeline="main")
    db.add(p)
    db.flush()
    plans.approve(db, p, "portal", "Once a day.", None, None)
    assert switch.plan_pipeline(db, "p1") == "main"
    assert run(db, ai=first_option)["pipeline"] == "main"  # no pipeline given: the plan's


def test_the_main_plan_offers_no_second_walking_exercise(db):
    main_setup(db)
    ok = allowed(db)
    seen, _ = walk_all(db, "main")  # PLAN has Walking: no walking-type for Sit to Stand
    assert seen and all(place(ok[k]) != "walking" for k in seen)
    no_walk = [k for k in PLAN if k != "walk"]  # no walking in the plan: walking-type may be offered
    skip, offered = ["x"], []
    while (out := run(db, plan=no_walk, skip=skip, pipeline="main"))["status"] == "ok":
        offered.append(out["exercise"]["activity_type"])
        skip.append(offered[-1])
    assert any(place(ok[k]) == "walking" for k in offered)


def test_switching_the_walking_exercise_itself_offers_walking(db):
    main_setup(db)
    out = run(db, kind="walk", skip=["x"], pipeline="main")
    assert place(allowed(db)[out["exercise"]["activity_type"]]) == "walking"
