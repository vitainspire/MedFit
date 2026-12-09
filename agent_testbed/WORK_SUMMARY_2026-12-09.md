# Work summary, 9 December 2026

## In short

- **No doctor selection (the portal).** In the main portal there are no
  doctors to choose: anyone enters the patient ID and every doctor gets the
  same screen. The doctor dropdown is gone; chats belong to the patient.
- **Old data cleared from the temp DB:** the 20 old per-doctor chats (with
  the AI's memory of them) and the 39 pending test drafts.
- **Review queue:** every patient's drafts waiting for review, with age and
  sex saved at "Generate plan" (no call to the patient service per patient).
- **The patient can report a problem with an exercise;** the doctor sees it
  with the date, the exercise and the note, and can mark it resolved.
- **The doctor can edit the current plan** in place; the patient's progress
  carries on, and every edit is kept.
- **815 automatic tests pass** (802 at the start of the day). Branch `nodoc`.

## 1. The portal: no doctor selection

The UI plan from the morning (`UI_PLAN_2026-12-09.md`) had the doctor chosen
in our app. Changed the same day: in the portal there is no doctor to choose.

| What | Before | Now |
|---|---|---|
| Doctor tab | Choose a doctor, then a patient | Paste the patient ID (or pick a patient); same screen for every doctor |
| Chats | Each doctor's own chats per patient | The patient's chats, shared by every doctor (`chat:{patient_id}`, then `chat:{patient_id}:xxxx` for New chat) |
| Review queue | Drafts this doctor generated | Every patient's pending drafts |
| Who did it | The doctor's clinic ID | `portal` in the same columns (`doctor_id`, `by_doctor`, `reviewed_by`, `closed_by`); older rows keep their doctor IDs |
| Approve / Reject | — | Optional "Your name" box, saved as `reviewer_name` on the draft and the plan; "Approved by <name>" on the Doctor tab |
| Patient page | "From Dr. <name>" | "From your doctor" for portal plans; older plans keep the doctor's name |

- The API no longer takes `doctor_id` on chat, assess, cross-out, main
  condition, approve, reject or close case (an old `doctor_id` sent is ignored).
- Not used by the screen any more, but kept in the API: `GET /doctors`,
  `GET /patients/{id}/doctors`, and `doctor_id` on `GET /patients`.
- No database migration was needed: the doctor columns are plain text.
- Removed: `store/chats.py` `legacy_id()` and `import_old()` (and its call in
  `store/seed.py`), `doctor_id` in `agent/state.py`.
- Known issue #2 (the backend doesn't check the doctor is the patient's
  doctor) no longer applies: there is no doctor to check.
- **Open:** there is no login, so the typed name is not checked.

## 2. Temp DB clean-up

| What | Rows deleted | Why |
|---|---|---|
| Old chats: `chat_threads`, `messages`, `checkpoints`, `checkpoint_blobs`, `checkpoint_writes` | 20, 86, 20, 77, 1 | Per-doctor chats, of no use in the portal (decided by the user) |
| Pending drafts (`plan_proposals`, status `pending`) | 39 (7 AI, 32 "doctor must write"), 21 Oct – 8 Dec | Test drafts only (decided by the user) |

Approved plans, assessments and progress were not touched. Each deletion ran
in one transaction and only on the rows named.

## 3. Review queue: age and sex without extra calls

- **Seen:** after the queue showed every patient's drafts, the backend log
  filled with one `/demographics` call per patient in the queue (37), again
  after every backend restart (`--reload`), because age and sex were fetched
  for each one.
- **Now:** age and sex are saved on the assessment when the doctor clicks
  Generate plan (the record is already loaded then): new columns
  `assessments.age`, `assessments.sex`. The queue reads them from the temp DB:
  no calls to the patient service.
- The patient dropdown is unchanged: one call for the list; age and sex show
  for patients opened in the last 24 hours, "?" for the others.
- `patient_briefs()` (`app/clinic_api.py`, `app/clinic.py`) is no longer used.

## 4. The patient reports a problem with an exercise

- **Patient tab:** under each exercise a small "Report a problem" link: a
  text box ("pain in the knee, too hard, dizzy") and "Send to my doctor". The
  card then shows "Sent to your doctor on <date>: <note>", and "✓ Your doctor
  marked this resolved" once the doctor has.
- **Doctor tab:** in the "Current plan" card, "⚠ Problems reported by the
  patient: N open": date · exercise: note, open ones first. "Mark resolved"
  (and "Reopen"); resolved ones are greyed with "✓ Resolved <date>".
  Problems from an earlier plan are kept and marked "(earlier plan)".
- **Rules:** only on the current plan; a note of 1–500 characters; the date
  is the patient's phone date (as for the ticks).
- **Stored:** new table `exercise_issues` (plan, exercise, exercise name, day,
  note, `resolved_at`).
- **API:** `POST /patients/{id}/issues` `{plan_id, activity_type, note, today}`;
  `GET /patients/{id}/issues`; `POST /patients/{id}/issues/{issue_id}/resolve`
  `{resolved}`.

## 5. The doctor edits the current plan

- **Doctor tab:** "✎ Edit plan" on the "Current plan" card opens the same
  editor as a draft: doses, days a week, notes, remove or add exercises,
  instructions, optional name. "Save changes" or "Cancel".
- **In place:** the plan keeps its ID, so the patient's ticks and the 7-day
  progress carry on; the change shows on the patient's page straight away.
  Only a newly approved plan starts fresh, as before.
- As for drafts, the safety grid only warns; only input errors are refused.
- **History:** every edit is kept in the new table `plan_edits` (before,
  after, what changed, the typed name). The card shows "last edited <date>
  by <name>". Saving an unchanged plan records nothing.
- **API:** `POST /plans/{plan_id}/edit` `{reviewer_name?, instructions,
  exercises}`; only the patient's current plan (else 409).
- **Not checked:** the edit doesn't re-read the patient's record. For a
  fresh assessment, "Generate plan" is still the way.

## 6. Tests and checks

- Automatic tests: **815 pass** (802 at the start). New or changed:
  `test_chats.py` (chats by patient), `test_doctor.py` (queue of every
  patient with age and sex, typed name on approve and reject, no doctor-name
  lookup for the portal), `test_progress.py` (problems: date, exercise, note,
  newest first, kept across plans, refused cases, resolve and undo; plan edit:
  same ID, ticks carry on, history, unchanged plan), `test_save_turn.py`.
- On the real backend (test rows removed afterwards; P1's plan put back):
  chat by patient with two questions (the follow-up remembered the first),
  another patient's chat refused, review queue, reporting and resolving a
  problem, editing P1's Walking from 10 to 15 minutes (patient page showed it
  on the same plan).
- The temp DB's pooler allows 15 connections: a test server running next to
  the usual backend hit the limit once ("max clients reached").

## 7. New in the temp DB (added when the backend starts)

| Table | Change |
|---|---|
| `plans`, `plan_proposals` | column `reviewer_name` |
| `assessments` | columns `age`, `sex` |
| `exercise_issues` | new table; column `resolved_at` |
| `plan_edits` | new table |

## 8. All changes today

- Backend: `store/models.py`, `store/seed.py`, `store/chats.py`,
  `store/plans.py`, `store/progress.py`, `agent/main.py`, `agent/state.py`,
  `agent/draft.py`, `agent/assess.py`, `app/main.py`.
- Frontend: `App.jsx` (no doctor dropdown, queue, chat), `AgentPanel.jsx`
  (name on approve/reject, problems with resolve, plan editor),
  `PatientPlan.jsx` (report a problem), `styles.css`.
- Tests: `test_chats.py`, `test_doctor.py`, `test_progress.py`,
  `test_save_turn.py`.
- Docs: `README.md`, `UI_PLAN_2026-12-09.md`, this file.

## 9. Next steps

1. Commit and push on `nodoc` (code, and the docs if wanted), then a pull
   request to `main`.
2. Check on screen: Doctor tab by patient ID, chat, Generate plan and the
   queue's age and sex, report a problem on the Patient tab, resolve it,
   edit the current plan.
3. The open questions for the manager in `UI_PLAN_2026-12-09.md` (how the
   patient gets their page, language, what progress should hold).
4. Later: the DigiSwasthya link with the patient ID; a login, so the name on
   approvals and edits is checked.
