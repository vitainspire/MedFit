import { useEffect, useState } from "react";
import { api } from "./api.js";
import WeekTable from "./WeekTable.jsx";

// Doctor tab: the agent's own data for one patient (temporary database).
// "Generate plan" assesses the patient and drafts a plan; the draft is
// reviewed here. The doctor has the final say: exercises and doses can be
// changed freely, and the safety grid only shows a small warning.

const KIND = { starter: "First plan", update: "Update to current plan" };
const SOURCE = { ai: "AI draft", rules: "Rules draft", doctor: "Doctor must write" };
// 2026-12-22: two drafts side by side, one per pipeline (agent/draft.py generate_plan).
const PIPELINE = {
  balanced: ["Balanced plan", "Walking, leg and upper-body strength, balance or the main condition, breathing."],
  main: ["Main-condition plan", "Only exercises our research links to the main condition(s), at most 5."],
};
const dose = (d) => (d ? `${d.sets} × ${d.amount}` : "—");
// How far back readings count for "Generate plan". Older readings can only make
// the plan stricter (an old BP counts only if high); lab results always count
// for 6 months.
const READING_DAYS = [
  [90, "last 90 days"],
  [180, "last 6 months"],
  [365, "last year"],
];

export default function AgentPanel({ patientId, version, onChanged }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [readingDays, setReadingDays] = useState(90);
  const [editing, setEditing] = useState(false); // the current plan's editor is open (2026-12-09)
  // 2026-12-10: a suggested change applied from a reported problem: the editor opens with it filled in.
  const [editStart, setEditStart] = useState(null);
  // 2026-12-22: a cross-out or main-condition change in the shared box refreshes both drafts' warnings.
  const [crossVersion, setCrossVersion] = useState(0);

  useEffect(() => {
    setError("");
    api("GET", `/patients/${patientId}/agent`)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [patientId, version]);

  async function generate() {
    if ((data?.pending || data?.pending_main) && !window.confirm("Drafts are already waiting. Replace them with new ones?")) return;
    setBusy(true);
    setError("");
    try {
      await api("POST", `/patients/${patientId}/assess`, { reading_days: readingDays });
      onChanged();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  if (!data) return error ? <p className="error">{error}</p> : null;
  const { plan, pending, pending_main, assessment, open_case } = data;

  return (
    <>
      <div className="card row-between plan-bar">
        <span className="plan-bar-title">
          <span>Exercise plan</span>
          {busy && <span className="small muted busy-line"><span className="spinner" aria-hidden="true" />Assessing the record and drafting… (about 20 s)</span>}
        </span>
        <label className="small inline" title="Older readings can only make the plan stricter. Lab results always count for 6 months.">
          Readings from{" "}
          <select value={readingDays} onChange={(e) => setReadingDays(Number(e.target.value))} disabled={busy}>
            {READING_DAYS.map(([days, label]) => (
              <option key={days} value={days}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <button className="primary" onClick={generate} disabled={busy}>
          {busy ? "Working…" : pending || pending_main ? "Generate again" : "Generate plans"}
        </button>
      </div>
      {error && <p className="error small pad">{error}</p>}
      {open_case && <CaseCard c={open_case} onChanged={onChanged} />}
      {(pending || pending_main) && (
        // 2026-12-22: the balanced and the main-condition drafts side by side; approving one replaces the other.
        // The assessment and the conditions belong to the patient, not to one draft: one box above both.
        <>
        <PatientConditions patientId={patientId} assessment={assessment} conditions={(pending || pending_main).conditions}
                           crossVersion={crossVersion} onCrossed={() => setCrossVersion((v) => v + 1)} />
        <div className="review-pair">
          {pending ? (
            <ReviewCard key={pending.id} p={pending} patientId={patientId} crossVersion={crossVersion} onChanged={onChanged} />
          ) : (
            <div />
          )}
          {pending_main ? (
            <ReviewCard key={pending_main.id} p={pending_main} patientId={patientId} crossVersion={crossVersion}
                        onChanged={onChanged} secondary />
          ) : pending && pending.source !== "doctor" ? (
            <div className="card notice review-card routine">
              <div className="row-between review-head">
                <h2>{PIPELINE.main[0]}</h2>
              </div>
              <p className="small muted">
                No main-condition draft: no main condition is set, or no allowed exercise has research for it.
                Use the balanced plan, or set a main condition and generate again.
              </p>
            </div>
          ) : null}
        </div>
        </>
      )}
      <div className="card current-plan">
        <div className="row-between current-head">
          <h2>Current plan</h2>
          {plan && !editing && (
            <button className="btn-secondary btn-icon" onClick={() => { setEditStart(null); setEditing(true); }}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
                   strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M12 20h9" />
                <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" />
              </svg>
              Edit plan
            </button>
          )}
        </div>
        {plan && editing ? (
          <PlanEditor plan={plan} patientId={patientId} start={editStart} onCancel={() => setEditing(false)}
                      onSaved={() => { setEditing(false); onChanged(); }} />
        ) : plan ? (
          <>
            <div className="small muted">
              Approved{plan.reviewer_name ? ` by ${plan.reviewer_name}` : ""} · {plan.given_on}
              {plan.last_edit && ` · last edited ${plan.last_edit.on}${plan.last_edit.by ? ` by ${plan.last_edit.by}` : ""}`}
            </div>
            {/* 2026-12-10 (D1): the instructions aren't repeated here: the doctor read them before
                approving. They stay in the plan editor and on the patient page. */}
            <div className="plan-rows">
              {plan.exercises.map((e, i) => (
                <div key={i} className="small plan-row">
                  <span className="plan-row-name">{e.name}</span>
                  <span className="plan-row-dose">{e.sets} × {e.amount} {e.unit}</span>
                  {e.days_per_week ? (
                    <span className="plan-row-days">{e.days_per_week >= 7 ? "every day" : `${e.days_per_week} days a week`}</span>
                  ) : null}
                  {e.notes && <span className="muted plan-row-note">({e.notes})</span>}
                </div>
              ))}
            </div>
            <PlanProgress patientId={patientId} plan={plan} version={version} />
          </>
        ) : (
          <div className="small muted">No approved plan yet.</div>
        )}
        <PlanIssues patientId={patientId} plan={plan} version={version} onChanged={onChanged}
                    onApply={(start) => { setEditStart(start); setEditing(true); }} />
      </div>
    </>
  );
}

// The patient's progress on the current plan (2026-12-09), read-only: what
// they ticked on the patient page over the last 7 days.
const shortDay = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric" });

// Problems the patient reported with an exercise (2026-12-09), newest first:
// date, exercise and the patient's note. Earlier plans' problems are kept and marked.
// The doctor marks each one resolved (or open again); open ones first.
function PlanIssues({ patientId, plan, version, onChanged, onApply }) {
  const [issues, setIssues] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const currentPlanId = plan?.id;

  useEffect(() => {
    api("GET", `/patients/${patientId}/issues`)
      .then((out) => setIssues(out.issues))
      .catch(() => setIssues([]));
  }, [patientId, version]);

  // 2026-12-10: the suggestion is made in the background after the patient sends the problem: check back a few times.
  const pending = issues.some((x) => !x.resolved_on && x.suggestion_status === "pending");
  useEffect(() => {
    if (!pending) return;
    let tries = 0;
    const t = setInterval(() => {
      tries += 1;
      api("GET", `/patients/${patientId}/issues`).then((out) => setIssues(out.issues)).catch(() => {});
      if (tries >= 12) clearInterval(t);
    }, 5000);
    return () => clearInterval(t);
  }, [pending, patientId]);

  async function post(path, body, id) {
    setError("");
    setBusy(id);
    try {
      const out = await api("POST", `/patients/${patientId}/issues/${id}/${path}`, body);
      setIssues(out.issues);
      if (path === "resolve") onChanged();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy("");
    }
  }

  // The plan with the suggestion filled in, for the plan editor.
  function apply(x) {
    const s = x.suggestion;
    const name = x.exercise;
    let exercises = plan.exercises;
    let note;
    let changed = null;
    let was = null;
    const old = exercises.find((e) => e.activity_type === x.activity_type);
    if (s.action === "pause") {
      exercises = exercises.filter((e) => e.activity_type !== x.activity_type);
      note = `Suggested: ${name} taken out (paused).`;
    } else {
      exercises = exercises.map((e) => (e.activity_type === x.activity_type ? { ...s.exercise } : e));
      note = s.action === "replace" ? `Suggested: ${name} replaced with ${s.exercise.name}.`
                                    : `Suggested: ${name} at an easier dose.`;
      // D2: mark the changed exercise in the editor and show what it was before.
      changed = s.exercise.activity_type;
      if (old) {
        const dose = `${old.sets ? `${old.sets} × ` : ""}${old.amount ?? ""} ${old.unit || ""}`.trim();
        was = s.action === "replace" ? `${old.name}, ${dose}` : dose;
      }
    }
    onApply({ exercises, note, changed, was });
  }

  if (!issues.length) return null;
  const open = issues.filter((x) => !x.resolved_on);
  const shown = [...open, ...issues.filter((x) => x.resolved_on)];
  return (
    <div className={`plan-issues ${open.length ? "" : "all-resolved"}`}>
      <div className="issues-head">
        <span className="issues-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
               strokeLinecap="round" strokeLinejoin="round">
            <path d="M12 9v4M12 17h.01" />
            <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" />
          </svg>
        </span>
        <strong>
          {open.length ? `Problems reported by the patient: ${open.length} open` : "Problems reported by the patient: all resolved"}
          {issues.length > open.length && open.length ? ` · ${issues.length - open.length} resolved` : ""}
        </strong>
      </div>
      {shown.map((x) => {
        const current = x.plan_id === currentPlanId;
        const inPlan = current && plan?.exercises.some((e) => e.activity_type === x.activity_type);
        return (
          <div key={x.id}
               className={`small issue-block ${x.resolved_on ? "resolved" : ""} ${!x.resolved_on && x.warning?.length ? "has-warning" : ""}`}>
            <div className="row-item issue-row">
              <span>
                <strong>{x.day}</strong> · {x.exercise}
                {!current && <span className="muted"> (earlier plan)</span>}: {x.note}
                {x.resolved_on && <span className="good"> · ✓ Resolved {x.resolved_on}</span>}
              </span>
              <button className="link" disabled={busy === x.id} onClick={() => post("resolve", { resolved: !x.resolved_on }, x.id)}>
                {x.resolved_on ? "Reopen" : "Mark resolved"}
              </button>
            </div>
            {!x.resolved_on && x.warning?.length > 0 && (
              <div className="issue-warning">
                ⚠ Warning sign in the note: {x.warning.join(", ")}. The patient was told to stop and contact the doctor.
              </div>
            )}
            {!x.resolved_on && current && (
              <Suggestion x={x} inPlan={inPlan} busy={busy === x.id} onApply={() => apply(x)}
                          onDismiss={() => post("suggestion/dismiss", {}, x.id)}
                          onAgain={() => post("suggest", {}, x.id)} />
            )}
          </div>
        );
      })}
      {error && <p className="error small">{error}</p>}
    </div>
  );
}

// The suggested change under a reported problem (2026-12-10, agent/issue_advice.py).
const ACTION = { replace: "Replace", lower_dose: "Easier dose", pause: "Pause", keep: "No change" };
function Suggestion({ x, inPlan, busy, onApply, onDismiss, onAgain }) {
  const s = x.suggestion;
  if (x.suggestion_status === "pending") return <div className="suggestion muted">Preparing a suggestion…</div>;
  if (!s || x.suggestion_status === "failed") {
    return (
      <div className="suggestion muted">
        No suggestion yet. <button className="link" disabled={busy} onClick={onAgain}>{busy ? "Working…" : "Suggest a change"}</button>
      </div>
    );
  }
  if (s.dismissed) {
    return (
      <div className="suggestion muted">
        Suggestion dismissed. <button className="link" disabled={busy} onClick={onAgain}>{busy ? "Working…" : "Suggest again"}</button>
      </div>
    );
  }
  const what = s.action === "replace" ? `replace with ${s.exercise.name}, ${s.exercise.sets} × ${s.exercise.amount} ${s.exercise.unit}`
    : s.action === "lower_dose" ? `${s.from.sets} × ${s.from.amount} → ${s.exercise.sets} × ${s.exercise.amount} ${s.exercise.unit || ""}`
    : s.action === "pause" ? "take it out of the plan until checked" : "keep it as it is";
  const canApply = inPlan && ["replace", "lower_dose", "pause"].includes(s.action) && s.status === "ok";
  return (
    <div className={`suggestion ${s.status}`}>
      <div>
        <strong>{s.status === "ok" ? `Suggested (${s.source === "ai" ? "AI" : "rules"}): ${ACTION[s.action]}` : s.status === "warning" ? "No exercise suggested" : "A doctor decides"}</strong>
        {s.status === "ok" && <span>: {what}</span>}
      </div>
      <div className="muted">{s.reason}</div>
      {s.found?.length > 0 && <div className="muted">Found in the note: {s.found.join(", ")}</div>}
      {s.ask && <div>Ask: “{s.ask}”</div>}
      <div className="actions">
        {canApply && <button className="primary small" disabled={busy} onClick={onApply}>Apply in plan editor</button>}
        <button className="btn-secondary small" disabled={busy} onClick={onAgain}>{busy ? "Working…" : "Suggest again"}</button>
        <button className="link" disabled={busy} onClick={onDismiss}>Dismiss</button>
      </div>
    </div>
  );
}

// The doctor edits the current plan in place (2026-12-09): the same plan, so the
// patient's ticks carry on; each edit is kept with what it was before. Like a
// draft, the safety grid only warns, nothing is blocked.
function PlanEditor({ plan, patientId, start, onCancel, onSaved }) {
  const [exercises, setExercises] = useState((start?.exercises || plan.exercises).map((e) => ({ ...e })));
  const [instructions, setInstructions] = useState(plan.instructions);
  const [reviewer, setReviewer] = useState("");
  const [catalog, setCatalog] = useState([]);
  const [warnings, setWarnings] = useState({});
  const [schedule, setSchedule] = useState({});  // 2026-12-10: the weekly timetable, from /plans/check
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const conditions = plan.conditions || [];

  useEffect(() => {
    const params = new URLSearchParams({ conditions: conditions.join(","), patient_id: patientId });
    api("GET", `/exercises?${params}`).then(setCatalog).catch((e) => setError(e.message));
  }, [plan.id, patientId]);

  useEffect(() => {
    const valid = exercises.filter((e) => e.sets >= 1 && e.amount > 0);
    const t = setTimeout(() => {
      api("POST", "/plans/check", { conditions, exercises: valid.map(payload), patient_id: patientId })
        .then((out) => { setWarnings(out.warnings); setSchedule(out.schedule || {}); })
        .catch(() => {});
    }, 300);
    return () => clearTimeout(t);
  }, [exercises, patientId]);

  const update = (i, field, value) => setExercises((xs) => xs.map((x, j) => (j === i ? { ...x, [field]: value } : x)));
  const remove = (i) => setExercises((xs) => xs.filter((_, j) => j !== i));
  const [switching, setSwitching] = useState(null);  // fix 23: the activity_type whose smart switch is open
  const replace = (i, x) => { setExercises((xs) => xs.map((y, j) => (j === i ? x : y))); setSwitching(null); };
  function add(kind) {
    const e = catalog.find((c) => c.activity_type === kind);
    if (!e) return;
    setExercises((xs) => [...xs, { activity_type: kind, name: e.name, unit: e.unit, sets: e.default_sets,
                                   amount: e.default_amount, notes: e.verdict === "modify" ? e.notes : "",
                                   days_per_week: e.days_per_week }]);
  }

  async function save() {
    setSaving(true);
    setError("");
    try {
      await api("POST", `/plans/${plan.id}/edit`, { reviewer_name: reviewer.trim() || null, instructions,
                                                     exercises: exercises.map(payload) });
      onSaved();
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  const unused = catalog.filter((c) => !exercises.some((e) => e.activity_type === c.activity_type));
  const allowedToAdd = unused.filter((c) => c.verdict === "safe" || c.verdict === "modify");
  const otherToAdd = unused.filter((c) => c.verdict !== "safe" && c.verdict !== "modify");
  const infoOf = (kind) => catalog.find((c) => c.activity_type === kind);
  return (
    <div className="plan-editor">
      {start?.note && <p className="small suggestion-applied">✦ {start.note} Check it, then Save changes.</p>}
      <p className="small muted">
        Changes go to the patient's page straight away. Their progress carries on.
      </p>
      <div className="exercises">
        {exercises.map((e, i) => (
          <div key={e.activity_type}
               className={"exercise" + (start?.changed === e.activity_type ? " suggested" : "")}>
            {start?.changed === e.activity_type && (
              <p className="suggested-tag small">
                ✦ Suggested change{start.was ? ` · was: ${start.was}` : ""}
              </p>
            )}
            <div className="row-between">
              <strong className="small">{e.name}</strong>
              <span>
                <SwitchButton active={switching === e.activity_type}
                              onClick={() => setSwitching(switching === e.activity_type ? null : e.activity_type)} />
                <button className="link danger small" onClick={() => remove(i)}>
                  Remove
                </button>
              </span>
            </div>
            {e.switched_from && <p className="ai-switched small"><Sparkle size={12} /> Smart switch · was: {e.switched_from}</p>}
            {switching === e.activity_type && (
              <SmartSwitch e={e} exercises={exercises} conditions={conditions} patientId={patientId}
                           onUse={(x) => replace(i, x)} onClose={() => setSwitching(null)} />
            )}
            {e.why && e.switched_from && <div className="small muted why">Why: {e.why}</div>}
            <DoseRow e={e} info={infoOf(e.activity_type)} update={(k, v) => update(i, k, v)} />
            <input className="small" value={e.notes || ""} placeholder="Note for the patient (optional)"
                   onChange={(ev) => update(i, "notes", ev.target.value)} />
            {(warnings[e.activity_type] || []).map((w, j) => (
              <div key={j} className="warning">⚠ {w}</div>
            ))}
          </div>
        ))}
        {exercises.length === 0 && <div className="small muted">No exercises.</div>}
      </div>
      <WeekPlan exercises={exercises} schedule={schedule} startIso={plan.given_on} />
      <div className="add-exercise">
        <select className="small" value="" onChange={(ev) => add(ev.target.value)} disabled={!unused.length}>
          <option value="">+ Add an exercise…</option>
          {allowedToAdd.map((c) => (
            <option key={c.activity_type} value={c.activity_type}>
              {c.name}
              {c.verdict === "modify" && c.notes ? ` (${short(c.notes, 50)})` : ""}
            </option>
          ))}
          {otherToAdd.length > 0 && (
            <optgroup label="Other exercises (a warning if added)">
              {otherToAdd.map((c) => (
                <option key={c.activity_type} value={c.activity_type}>
                  {c.name} ({c.verdict})
                </option>
              ))}
            </optgroup>
          )}
        </select>
      </div>
      <label className="sub">
        Instructions for the patient
        <textarea rows={6} value={instructions} onChange={(e) => setInstructions(e.target.value)} />
      </label>
      {error && <p className="error small">{error}</p>}
      <div className="actions review-actions">
        <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} maxLength={100}
               placeholder="Your name (optional)" aria-label="Your name (optional)" />
        <button className="primary" disabled={saving || !instructions.trim()} onClick={save}>
          {saving ? "Saving…" : "Save changes"}
        </button>
        <button className="link" onClick={onCancel} disabled={saving}>
          Cancel
        </button>
      </div>
    </div>
  );
}

function PlanProgress({ patientId, plan, version }) {
  const [progress, setProgress] = useState(undefined);

  useEffect(() => {
    const today = new Date().toLocaleDateString("en-CA"); // this computer's date, YYYY-MM-DD
    api("GET", `/patients/${patientId}/progress?today=${today}`)
      .then((out) => setProgress(out.progress))
      .catch(() => setProgress(null));
  }, [patientId, plan.id, version]);

  if (progress === undefined) return <p className="small muted">Loading the patient's progress…</p>;
  if (!progress) return null;
  const name = (kind) => plan.exercises.find((e) => e.activity_type === kind)?.name || kind;
  // 2026-12-10: this plan-week (Day 1 = the approval day) against the timetable.
  // ✓ done on a planned day · ✓ (blue) done on another day (extra) · – planned, missed · ○ planned, still to come.
  const cell = (d, kind) => {
    const planned = d.scheduled.includes(kind);
    if (d.done.includes(kind)) return <span className={planned ? "tick" : "tick extra"} title={planned ? "Done" : "Done on an extra day"}>✓</span>;
    if (!planned) return "";
    return d.future ? <span className="muted" title="Planned">○</span> : <span className="missed" title="Planned, not done">–</span>;
  };
  return (
    <div className="plan-progress">
      <div className="row-between">
        <strong className="small">
          Patient's progress: week {progress.week_number} ({shortDay(progress.days[0].date)} – {shortDay(progress.days[6].date)})
        </strong>
        <span className="small muted">
          {progress.active_days
            ? `Exercised on ${progress.active_days} day${progress.active_days === 1 ? "" : "s"} since ${progress.started_on} · last on ${progress.last_done}`
            : "Nothing marked as done yet"}
        </span>
      </div>
      <div className="progress-table">
        <table className="small">
          <thead>
            <tr>
              <th>Exercise</th>
              {progress.days.map((d) => (
                <th key={d.date} className={`day ${d.date === progress.today ? "today" : ""}`}>{shortDay(d.date)}</th>
              ))}
              <th>This week</th>
            </tr>
          </thead>
          <tbody>
            {progress.week.map((w) => (
              <tr key={w.activity_type}>
                <td>{name(w.activity_type)}</td>
                {progress.days.map((d) => (
                  <td key={d.date} className={`day ${d.date === progress.today ? "today" : ""}`}>{cell(d, w.activity_type)}</td>
                ))}
                <td className={w.counted >= w.target_days ? "good" : w.counted ? "" : "muted"}>
                  {w.counted} of {w.target_days} days{w.extra_days > 0 ? ` (${w.extra_days} extra)` : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="small muted legend">✓ done · <span className="tick extra">✓</span> done on another day · – planned, missed · ○ planned, to come</p>
    </div>
  );
}

// The weekly timetable under a draft or the plan editor (2026-12-10), rebuilt as
// the doctor changes the days a week. A draft's Day 1 is the day it's approved.
function WeekPlan({ exercises, schedule, startIso = null }) {
  const rows = exercises.filter((e) => schedule[e.activity_type])
    .map((e) => ({ name: e.name || e.activity_type, days: schedule[e.activity_type] }));
  if (!rows.length) return null;
  return (
    <div className="week-plan">
      <strong className="small">The patient's week</strong>
      <span className="small muted">
        {startIso ? " · the week starts on the day the plan was approved" : " · Day 1 is the day you approve the plan"}
      </span>
      <WeekTable rows={rows} startIso={startIso} className="small" />
    </div>
  );
}

// The latest readings the reading rules tested, e.g. "BP 150/95 (2026-10-20) ·
// Hb 6 g/dL (2026-06-06, older reading) · none in the last 90 days for Sugar".
const READING = {
  bp: ["BP", (r) => `${r.sys}/${r.dia}`],
  sugar: ["Sugar", (r) => `${r.low === r.high ? r.high : `${r.low}–${r.high}`} mg/dL`],
  hb: ["Hb", (r) => `${r.value} g/dL`],
  spo2: ["SpO2", (r) => `${r.value}%`],
  pulse: ["Pulse", (r) => `${r.value}/min`],
  hba1c: ["HbA1c", (r) => `${r.value}%`],
  tsh: ["TSH", (r) => `${r.value} mIU/L`],
};
function readingsText(readings) {
  const known = Object.keys(READING).filter((k) => k in readings);
  const seen = known
    .filter((k) => readings[k])
    .map((k) => {
      const r = readings[k];
      // BP is the average of the latest readings since fix 03 (2026-11-20).
      const when = r.count > 1 ? `average of ${r.count} readings, ${r.from} to ${r.date}` : r.date;
      return `${READING[k][0]} ${READING[k][1](r)} (${when}${r.older ? ", older reading" : ""})`;
    });
  const window = (READING_DAYS.find(([d]) => d === readings.days) || READING_DAYS[0])[1];
  const extra = readings.days > 90 ? ` (older readings included by the doctor: ${window})` : "";
  const missing = known.filter((k) => !readings[k]);
  // Each reading has its own window (SpO2 30 days, Hb 180…); older assessments have one for all.
  const none = readings.windows
    ? missing.length && `none recent for ${missing.map((k) => `${READING[k][0]} (${readings.windows[k]} days)`).join(", ")}`
    : missing.length && `none in the ${window} for ${missing.map((k) => READING[k][0]).join(", ")}`;
  return [...seen, none].filter(Boolean).join(" · ") + extra;
}

const short = (text, n) => (text.length > n ? `${text.slice(0, n - 1)}…` : text);
const plainName = (name) => name.replace(/\s*\(.*?\)/g, "").trim() || name;
const RECENT_DAYS = 90; // a cross-out of a condition recorded this recently shows a small warning (fix 17 F)

// The latest date in a condition's evidence ("visit 2026-10-27, diagnosis: …").
function lastRecorded(assessment, code) {
  const c = (assessment?.conditions || []).find((x) => x.code === code);
  const days = (c?.evidence || []).flatMap((line) => String(line).match(/\d{4}-\d{2}-\d{2}/g) || []);
  return days.length ? days.sort().at(-1) : null;
}

// Fix 17 F (2026-12-01): one line per condition: what it leaves out, and a button to cross it
// out when it is no longer active (its exercises come back into the list, unless another
// condition still leaves them out) or to uncross it. Saved for the patient; it stays until
// uncrossed, or until a later visit records the condition again. A "doctor must write"
// condition is locked; what the readings leave out can't be crossed out (a new reading changes it).
function ConditionButtons({ buttons, assessment, onToggle, onMain }) {
  if (!buttons.conditions.length && !buttons.fixed.length) return null;
  const today = new Date();
  // Fix 19: the main condition(s). A change posts the whole new list; [] goes back to the record's.
  const mains = buttons.conditions.filter((c) => c.main).map((c) => c.code);
  return (
    <div className="small condition-buttons">
      <strong>Conditions for choosing exercises</strong>
      <ul>
        {buttons.conditions.map((c) => {
          const last = c.crossed ? lastRecorded(assessment, c.code) : null;
          const daysAgo = last ? Math.round((today - new Date(last)) / 86400000) : null;
          return (
            <li key={c.code}>
              {c.crossed ? <s>{plainName(c.name)}</s> : <strong>{plainName(c.name)}</strong>}
              {c.main && <span className="main-badge"> ★ Main</span>}{" "}
              {c.main ? (
                <button className="link small" onClick={() => onMain(mains.filter((m) => m !== c.code))}>
                  Not main
                </button>
              ) : c.can_be_main ? (
                <button className="link small" onClick={() => onMain([...mains, c.code])}>
                  Make main
                </button>
              ) : null}
              {" — "}
              {c.crossed
                ? `crossed out on ${c.crossed.at}: not used to choose exercises`
                : c.left_out.length
                  ? `left out: ${c.left_out.join(", ")}`
                  : "nothing left out"}{" "}
              {c.crossable ? (
                <button className="link small" onClick={() => onToggle(c.code, !c.crossed)}>
                  {c.crossed ? "Uncross" : "Cross out (no longer active)"}
                </button>
              ) : (
                <span className="muted">(a doctor must decide: can't be crossed out)</span>
              )}
              {c.crossed && daysAgo !== null && daysAgo <= RECENT_DAYS && (
                <div className="warning">⚠ Recorded {daysAgo} days ago ({last}).</div>
              )}
              {c.back && <div className="muted">{plainName(c.name)} {c.back}: crossed out no longer applies.</div>}
            </li>
          );
        })}
        {buttons.fixed.map((f, i) => (
          <li key={`fixed-${i}`} className="muted">
            {f.line} Left out: {f.left_out.join(", ")}. (A reading: can't be crossed out.)
          </li>
        ))}
      </ul>
    </div>
  );
}

// The dose as one plain row (fix 17 D, 2026-12-01), numbers still editable:
//   minutes / km (1 set only): [10] min a day · [5] days a week · up to 45 min
//   count:                     [2] rounds of [5] · [3] days a week · up to 3 × 12
//   seconds:                   [2] × hold [10] sec, each side · [3] days a week · up to 3 × 30 sec
// "up to" is the rules' limit (max_sets × max_amount): above it the doctor sees a warning.
function DoseRow({ e, info, update }) {
  const num = (k, value, min, max, int) => (
    <input type="number" min={min} max={max} step={int ? "1" : "any"} value={value}
           onChange={(ev) => update(k, (int ? parseInt(ev.target.value, 10) : parseFloat(ev.target.value)) || 0)} />
  );
  const sets = num("sets", e.sets, 1, undefined, true);
  const amount = num("amount", e.amount, 0, undefined, false);
  const days = num("days_per_week", e.days_per_week ?? info?.days_per_week ?? 3, 1, 7, true);
  const side = info?.per_side ? ", each side" : "";
  const single = info && info.max_sets === 1 && e.sets === 1; // walking, breathing: no "sets"
  const unit = e.unit === "count" ? "" : ` ${e.unit}`;
  const limit = !info ? null : single ? `up to ${info.max_amount}${unit}` : `up to ${info.max_sets} × ${info.max_amount}${unit}`;
  return (
    <div className="dose small">
      {single ? (
        <>{amount}<span>{e.unit} a day{side}</span></>
      ) : e.unit === "count" ? (
        <>{sets}<span>rounds of</span>{amount}<span>{side}</span></>
      ) : e.unit === "sec" ? (
        <>{sets}<span>× hold</span>{amount}<span>sec{side}</span></>
      ) : (
        <>{sets}<span>×</span>{amount}<span>{e.unit}{side}</span></>
      )}
      <span>·</span>
      {days}
      <span>days a week</span>
      {limit && <span className="muted">· {limit}</span>}
    </div>
  );
}

// A text of lines as a bulleted list (fix 17 B): one bullet per line, any leading "- " dropped.
function Bullets({ text }) {
  const lines = (text || "").split("\n").map((l) => l.replace(/^\s*-\s+/, "").trim()).filter(Boolean);
  return (
    <ul>
      {lines.map((l, i) =>
        // The AI rated the case severe (option B, 2026-12-01): a warning, never a stop, shown first and in bold.
        l.startsWith("AI suggests a doctor writes this plan") ? (
          <li key={i}>
            <strong>⚠ {l}</strong>
          </li>
        ) : (
          <li key={i}>{l}</li>
        )
      )}
    </ul>
  );
}

function AssessmentView({ a, crossed = {} }) {
  return (
    <div className="assessment">
      <div className="row-between">
        <strong className="small">Assessment</strong>
        <span className={`badge sev-${a.severity}`}>{a.severity}</span>
      </div>
      {a.ai_status === "failed" && (
        <div className="warning">
          ⚠ The AI check didn't run for this assessment: the rules' result is shown on its own. Generate the plan again to retry.
        </div>
      )}
      {a.problem && <p className="small">{a.problem}{a.body_area && <span className="muted"> · {a.body_area}</span>}</p>}
      {a.readings && Object.keys(a.readings).length > 0 && (
        <p className="small muted">Readings used for the plan: {readingsText(a.readings)}</p>
      )}
      {a.severe_reasons.length > 0 && (
        <ul className="small reasons">
          {a.severe_reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      )}
      <details className="small">
        <summary>
          Conditions ({a.conditions.length}){a.concerns.length > 0 && ` · concerns (${a.concerns.length})`}
        </summary>
        {a.conditions.map((c) => (
          <div key={c.code} className="row-item">
            {crossed[c.code] ? <s>{c.name}</s> : <strong>{c.name}</strong>}{" "}
            <span className="muted">
              · {c.found_by}{c.complaint_only && " · from a complaint only"}
              {crossed[c.code] && ` · crossed out on ${crossed[c.code].at} (not used to choose exercises)`}
            </span>
            {c.evidence.map((e, i) => (
              <div key={i} className="muted evidence">{e}</div>
            ))}
          </div>
        ))}
        {a.concerns.map((c, i) => (
          <div key={i} className="row-item">⚠ {c}</div>
        ))}
        {a.missing.length > 0 && <div className="row-item muted">Missing: {a.missing.join("; ")}</div>}
      </details>
    </div>
  );
}

// The assessment and the condition buttons (2026-12-22, two drafts): one box above both
// drafts, PatientConditions; crossing a condition out there bumps `crossVersion`, which
// refreshes this draft's list and warnings. `secondary`: the main-condition draft.
function PatientConditions({ patientId, assessment, conditions, crossVersion, onCrossed }) {
  // Fix 17 F: the condition buttons; crossVersion refreshes the list after a cross or uncross.
  const [buttons, setButtons] = useState({ conditions: [], fixed: [] });
  const [error, setError] = useState("");

  useEffect(() => {
    api("GET", `/patients/${patientId}/conditions?${new URLSearchParams({ conditions: conditions.join(",") })}`)
      .then(setButtons)
      .catch((e) => setError(e.message));
  }, [conditions, patientId, crossVersion]);

  async function post(path, body) {
    setError("");
    try {
      await api("POST", `/patients/${patientId}/${path}`, body);
      onCrossed();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className="card patient-conditions">
      {assessment && (
        <AssessmentView a={assessment}
                        crossed={Object.fromEntries(buttons.conditions.filter((c) => c.crossed).map((c) => [c.code, c.crossed]))} />
      )}
      <ConditionButtons buttons={buttons} assessment={assessment}
                        onToggle={(code, crossed) => post("crossed", { code, crossed })}
                        onMain={(codes) => post("main", { codes })} /* fix 19: used from the next "Generate again" */ />
      <p className="small muted">Applies to both plans. After a change, click <strong>Generate again</strong> to redraft them.</p>
      {error && <p className="error small">{error}</p>}
    </div>
  );
}

function ReviewCard({ p, patientId, crossVersion, onChanged, secondary = false }) {
  const [exercises, setExercises] = useState(p.exercises);
  const [instructions, setInstructions] = useState(p.instructions);
  const [catalog, setCatalog] = useState([]);
  const [warnings, setWarnings] = useState({});
  const [schedule, setSchedule] = useState({});  // 2026-12-10: the weekly timetable, from /plans/check
  const [note, setNote] = useState("");
  // The portal: no login, so the doctor may type their name; kept with the review (optional).
  const [reviewer, setReviewer] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const params = new URLSearchParams({ conditions: p.conditions.join(","), patient_id: patientId });
    api("GET", `/exercises?${params}`)
      .then(setCatalog)
      .catch((e) => setError(e.message));
  }, [p.conditions, patientId, crossVersion]);

  // Small warnings from the safety grid and the patient's BP reading, refreshed as the doctor edits. They never block.
  useEffect(() => {
    const valid = exercises.filter((e) => e.sets >= 1 && e.amount > 0);
    const t = setTimeout(() => {
      api("POST", "/plans/check", { conditions: p.conditions, exercises: valid.map(payload), patient_id: patientId })
        .then((out) => { setWarnings(out.warnings); setSchedule(out.schedule || {}); })
        .catch(() => {});
    }, 300);
    return () => clearTimeout(t);
  }, [exercises, p.conditions, patientId, crossVersion]);

  const update = (i, field, value) => setExercises((xs) => xs.map((x, j) => (j === i ? { ...x, [field]: value } : x)));
  const remove = (i) => setExercises((xs) => xs.filter((_, j) => j !== i));
  const [switching, setSwitching] = useState(null);  // fix 23: the activity_type whose smart switch is open
  const replace = (i, x) => { setExercises((xs) => xs.map((y, j) => (j === i ? x : y))); setSwitching(null); };
  function add(kind) {
    const e = catalog.find((c) => c.activity_type === kind);
    if (!e) return;
    const notes = e.verdict === "modify" ? e.notes : "";
    setExercises((xs) => [...xs, { activity_type: kind, name: e.name, unit: e.unit, sets: e.default_sets,
                                   amount: e.default_amount, notes, days_per_week: e.days_per_week }]);
  }

  async function act(path, body) {
    setError("");
    try {
      await api("POST", `/proposals/${p.id}/${path}`, { reviewer_name: reviewer.trim() || null, ...body });
      onChanged();
    } catch (e) {
      setError(e.message);
    }
  }

  const unused = catalog.filter((c) => !exercises.some((e) => e.activity_type === c.activity_type));
  // Fix 17 F: the exercises the patient can do first ("modify" with its change); the rest folded, a warning if added.
  const allowedToAdd = unused.filter((c) => c.verdict === "safe" || c.verdict === "modify");
  const otherToAdd = unused.filter((c) => c.verdict !== "safe" && c.verdict !== "modify");
  const verdictOf = (kind) => catalog.find((c) => c.activity_type === kind);
  return (
    <div className={`card notice review-card ${p.source === "doctor" ? "priority" : "routine"}`}>
      <div className="row-between review-head">
        <div>
          <h2>{PIPELINE[p.pipeline]?.[0] || "Plan to review"}</h2>
          {p.source !== "doctor" && PIPELINE[p.pipeline] && <div className="small muted">{PIPELINE[p.pipeline][1]}</div>}
        </div>
        <span className="review-badges">
          <span className={`badge ${p.source === "doctor" ? "priority" : "routine"}`}>{SOURCE[p.source] || p.source}</span>
          <span className="badge">{KIND[p.kind] || p.kind}</span>
        </span>
      </div>
      {/* UI redesign (step 4): "Why this draft" and "Ask before approving" side by side. */}
      <div className="review-info">
        {p.source === "doctor" ? (
          <div className="small info-box">
            <strong>No AI draft for this patient</strong>
            <p>Add exercises below and write the instructions.</p>
          </div>
        ) : (
          // Fix 17 B (2026-12-01): the summary open, one bullet per line like "Ask before approving";
          // the full rule lines folded under "Details".
          <div className="small info-box">
            <strong>Why this draft</strong>
            <Bullets text={p.reason} />
            {p.reason_details && (
              <details>
                <summary>Details</summary>
                <Bullets text={p.reason_details} />
              </details>
            )}
          </div>
        )}
        {p.ask_first?.length > 0 && (
          // Fix 11 (2026-11-20): the same questions for every patient of a kind, a reminder (nothing to tick).
          <div className="small info-box ask">
            <strong>Ask before approving</strong>
            <ul>
              {p.ask_first.map((q, i) => (
                <li key={i}>{q}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
      {p.changes.length > 0 && (
        <table className="small">
          <tbody>
            {p.changes.map((c, i) => (
              <tr key={i}>
                <td>{c.name}</td>
                <td>
                  {dose(c.from)} → {dose(c.to)}
                </td>
                <td className="muted">{c.note}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className="exercises">
        {exercises.map((e, i) => (
          <div key={e.activity_type} className="exercise">
            <div className="row-between">
              <strong className="small">{e.name}</strong>
              <span>
                <SwitchButton active={switching === e.activity_type}
                              onClick={() => setSwitching(switching === e.activity_type ? null : e.activity_type)} />
                <button className="link danger small" onClick={() => remove(i)}>
                  Remove
                </button>
              </span>
            </div>
            {e.switched_from && <p className="ai-switched small"><Sparkle size={12} /> Smart switch · was: {e.switched_from}</p>}
            {switching === e.activity_type && (
              <SmartSwitch e={e} exercises={exercises} conditions={p.conditions} patientId={patientId} pipeline={p.pipeline}
                           onUse={(x) => replace(i, x)} onClose={() => setSwitching(null)} />
            )}
            <DoseRow e={e} info={verdictOf(e.activity_type)} update={(k, v) => update(i, k, v)} />
            {/* Fix 17 E (2026-12-01): no "How hard" on the doctor's card; the patient still sees it. */}
            {e.why && <div className="small muted why">Why: {e.why}</div>}
            <input className="small" value={e.notes} placeholder="Note for the patient (optional)"
                   onChange={(ev) => update(i, "notes", ev.target.value)} />
            {(warnings[e.activity_type] || []).map((w, j) => (
              <div key={j} className="warning">⚠ {w}</div>
            ))}
          </div>
        ))}
        {exercises.length === 0 && <div className="small muted">No exercises yet.</div>}
      </div>
      <WeekPlan exercises={exercises} schedule={schedule} />

      {/* Fix 17 (2026-12-01): the weekly walking line is gone; "Dose" in "Why this draft" says it.
          2026-12-09: the conditions sit under the exercise cards, full width, not as a card. */}


      {/* 2026-12-09: a small picker just above the instructions, not a card. */}
      <div className="add-exercise">
        <select className="small" value="" onChange={(ev) => add(ev.target.value)} disabled={!unused.length}>
          <option value="">+ Add an exercise…</option>
          {allowedToAdd.map((c) => (
            <option key={c.activity_type} value={c.activity_type}>
              {c.name}
              {c.verdict === "modify" && c.notes ? ` (${short(c.notes, 50)})` : ""}
            </option>
          ))}
          {otherToAdd.length > 0 && (
            <optgroup label="Other exercises (a warning if added)">
              {otherToAdd.map((c) => (
                <option key={c.activity_type} value={c.activity_type}>
                  {c.name} ({c.verdict})
                </option>
              ))}
            </optgroup>
          )}
        </select>
      </div>

      <label className="sub">
        Instructions for the patient
        <textarea rows={8} value={instructions} onChange={(e) => setInstructions(e.target.value)}
                  placeholder={p.source === "doctor" ? "Write the plan for the patient" : ""} />
      </label>
      {error && <p className="error small">{error}</p>}
      <div className="actions review-actions">
        <input value={reviewer} onChange={(e) => setReviewer(e.target.value)} maxLength={100}
               placeholder="Your name (optional)" aria-label="Your name (optional)" />
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note (required to reject)"
               aria-label="Note (required to reject)" />
        <button className="btn-danger" disabled={!note.trim()} onClick={() => act("reject", { note })}>
          Reject
        </button>
        <button className="primary btn-icon" disabled={!instructions.trim()}
                onClick={() => act("approve", { instructions, exercises: exercises.map(payload), note: note || null })}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4"
               strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M20 6 9 17l-5-5" />
          </svg>
          {secondary ? "Approve this plan" : "Approve plan"}
        </button>
      </div>
    </div>
  );
}

const payload = (e) => ({ activity_type: e.activity_type, sets: e.sets, amount: e.amount, notes: e.notes || "",
                          ...(e.days_per_week ? { days_per_week: e.days_per_week } : {}),
                          ...(e.switch_id ? { switch_id: e.switch_id } : {}) });

// Fix 23 (2026-12-24): ⇄ Smart switch on an exercise. Rules list the allowed options, the AI picks the
// first suggestion; "Show another" walks the rest by the rules. Nothing changes until the doctor saves.
const Sparkle = ({ size = 14 }) => (
  <svg width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
    <path d="M12 2l1.9 5.6L19.5 9.5l-5.6 1.9L12 17l-1.9-5.6L4.5 9.5l5.6-1.9z" />
    <path d="M19 14l.9 2.6 2.6.9-2.6.9L19 21l-.9-2.6-2.6-.9 2.6-.9z" opacity="0.7" />
  </svg>
);
function SwitchButton({ onClick, active }) {
  return (
    <button className={"ai-switch-btn" + (active ? " active" : "")} onClick={onClick}
            title="Suggest a better alternative for this patient">
      <Sparkle /> Smart switch
    </button>
  );
}
const THINKING = ["Checking the safety rules for this patient…", "Comparing the allowed exercises…",
                  "Matching the main condition…", "Choosing the best fit…"];

// The reason with the new exercise and the main conditions picked out.
function Marked({ text, terms }) {
  const words = terms.filter(Boolean).map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  if (!words.length) return text;
  const parts = text.split(new RegExp(`(${words.join("|")})`, "gi"));
  return parts.map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : part));
}

function SmartSwitch({ e, exercises, conditions, patientId, pipeline, onUse, onClose }) {
  const [s, setS] = useState(null);
  const [skip, setSkip] = useState([]);
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!busy) return;
    setStep(0);
    const t = setInterval(() => setStep((n) => Math.min(n + 1, THINKING.length - 1)), 900);
    return () => clearInterval(t);
  }, [busy]);

  async function ask(more) {
    const next = more && s?.exercise ? [...skip, s.exercise.activity_type] : skip;
    setBusy(true);
    setError("");
    try {
      const out = await api("POST", `/patients/${patientId}/switch`, {
        activity_type: e.activity_type, exercises: exercises.map((x) => x.activity_type), conditions, skip: next,
        ...(pipeline ? { pipeline } : {}) });
      setSkip(next);
      setS(out);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => { ask(false); }, []);

  if (busy) {
    return (
      <div className="ai-switch-card thinking" role="status" aria-live="polite">
        <div className="ai-head">
          <span className="ai-orb"><Sparkle size={16} /></span>
          <span className="ai-thinking-text" key={step}>{THINKING[step]}</span>
        </div>
        <div className="ai-skeleton"><span /><span /><span /></div>
      </div>
    );
  }
  const x = s?.exercise;
  const h = s?.highlights || {};
  return (
    <div className="ai-switch-card">
      <div className="ai-head row-between">
        <span className="ai-label">
          <span className="ai-orb small"><Sparkle size={12} /></span>
          {s?.source === "ai" ? "AI suggestion" : s?.status === "ok" ? "Rules suggestion" : "Smart switch"}
          {s?.pipeline === "main" && <span className="ai-chip research">Main-condition plan</span>}
        </span>
        <button className="ai-close" onClick={onClose} aria-label="Close">×</button>
      </div>
      {s?.status === "none" && <p className="small muted">{s.reason}</p>}
      {x && (
        <>
          <div className="ai-swap">
            <span className="ai-old">{e.name}</span>
            <span className="ai-arrow" aria-hidden="true">→</span>
            <span className="ai-new">{x.name}</span>
          </div>
          <div className="ai-chips">
            <span className="ai-chip dose">{x.sets} × {x.amount} {x.unit}</span>
            {x.days_per_week && <span className="ai-chip dose">{x.days_per_week} days a week</span>}
            <span className={"ai-chip " + (s.same_place ? "good" : "warn")}>
              {s.same_place ? `✓ Same job: ${s.place}` : `Different job: ${h.new_place} (no other ${s.place} left)`}
            </span>
            {h.research_for?.length > 0 && <span className="ai-chip research">★ Research for {h.research_for.join(", ")}</span>}
            {h.with_care && <span className="ai-chip warn" title={h.with_care}>⚠ With care</span>}
          </div>
          <p className="ai-reason"><Marked text={s.reason} terms={[x.name, ...(h.research_for || [])]} /></p>
          {h.with_care && <p className="ai-care small">⚠ {h.with_care}</p>}
        </>
      )}
      {error && <p className="error small">{error}</p>}
      <div className="ai-actions">
        {x && (
          <button className="ai-use" onClick={() => onUse({ ...x, switch_id: s.switch_id, switched_from: e.name, why: s.reason })}>
            Use this
          </button>
        )}
        {s?.status === "ok" && s.options_left > 0 && (
          <button className="btn-secondary small" onClick={() => ask(true)}>
            Show another <span className="muted">({s.options_left} more)</span>
          </button>
        )}
        {error && <button className="btn-secondary small" onClick={() => ask(false)}>Try again</button>}
      </div>
    </div>
  );
}

function CaseCard({ c, onChanged }) {
  const [note, setNote] = useState("");
  const [error, setError] = useState("");

  async function close() {
    setError("");
    try {
      await api("POST", `/cases/${c.id}/close`, { note: note || null });
      onChanged();
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <div className={`card notice ${c.urgency}`}>
      <div className="row-between">
        <strong>Open case</strong>
        <span className={`badge ${c.urgency}`}>{c.urgency}</span>
      </div>
      <div className="small">{c.reason}</div>
      <p className="small pre muted">{c.summary}</p>
      {error && <p className="error small">{error}</p>}
      <div className="actions">
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note (optional)" />
        <button className="link" onClick={close}>
          Close case
        </button>
      </div>
    </div>
  );
}
