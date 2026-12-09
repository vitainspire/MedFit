# Retest checklist: P1–P5 (8 December 2026)

The full on-screen retest of the 5 review patients after fixes 17–22, 18a and
bugs #3 and #4. Tick each box, and write what you saw in the "Notes" column
of the results table at the end. Previous run: `fixes/TEST_RUN_2026-11-30.md`.

## Before you start

- [ ] Backend restarted (`venv\Scripts\python -m uvicorn app.main:app --port 8001 --reload ...`); no errors in its log
- [ ] Frontend reloaded (http://localhost:5175)
- [ ] `GET /health` says the patient API is up (the colleague's API was failing on `/doctors` this morning)
- [ ] Doctor tab. For each patient: paste the full ID into "Find by patient id", then click **Generate again**

| | Patient ID | Age, main problem | Last run (30 Nov) |
|---|---|---|---|
| P1 | `6959e408-f855-4f21-82b7-87a346012529` | 57 M, BP, BMI 31.2, tinea | moderate, AI draft |
| P2 | `069d26fe-5bd8-4020-8fbe-5d473d44ce83` | 57, asthma, tinea | moderate, AI draft |
| P3 | `30ca6dbf-b0cc-4ebd-acf4-32eca41a1f53` | 66, asthma | moderate, AI draft |
| P4 | `03cf014c-6e1d-4ad9-8702-2227bb767ee6` | diabetes, vertigo | **severe**, doctor must write |
| P5 | `1123000d-f824-4e54-8d9e-2c6823f086c3` | diabetes, dermatitis, no BMI | mild, AI draft |

P4 is severe, so it has no exercises. For P4 check only the severe reason (section 2), the main condition (section 4) and the chat (section 5).

---

## 1. Fix 17: the shorter, readable draft (P1, P2, P3, P5)

Parts A to E have never been seen on screen.

| | Check | P1 | P2 | P3 | P5 |
|---|---|---|---|---|---|
| A | **Ask before approving:** a short list in plain words, no item repeated, condition items there (home BP for P1; reliever for P2, P3; feet, eyes and sugar treatment for P5) | [ ] | [ ] | [ ] | [ ] |
| B | **Why this draft:** a few plain points; the main condition line; the screening note once, at the end | [ ] | [ ] | [ ] | [ ] |
| C | **Each exercise's why:** starts with the main condition; only research-backed reasons; "safe for it, but not aimed at it" where we have no research | [ ] | [ ] | [ ] | [ ] |
| D | **Dose as one line:** "[10] min a day · [5] days a week · up to 45 min"; "[2] rounds of [5]"; "[2] × hold [10] sec, each side"; no sets box on 1-set exercises | [ ] | [ ] | [ ] | [ ] |
| E | **No "How hard:"** on the doctor's card (the Patient tab still shows it) | [ ] | [ ] | [ ] | [ ] |
| F | **Condition buttons:** already passed on P2 and P1 on 2 Dec. Repeat once on P2: cross out Tinea, the floor exercises come back, then uncross | — | [ ] | — | — |

## 2. Built on 30 Nov, never seen on screen

- [ ] **Doses line (all AI drafts):** "Doses are the starting doses from our exercise rules (not clinically reviewed yet); the AI does not set doses."
- [ ] **Provisional line (P1):** names the real reason, e.g. "the latest visit was N days ago (date), so the record may be out of date". It shouldn't say "based on 14 visits".
- [ ] **P4's severe reason:** quotes the vertigo: "Something else / not listed needs a doctor: visit 2026-10-28, diagnosis: "Vertigo and Generalised weakness"". No internal code like `other_unlisted`.

## 3. Open items from the 30 Nov run (4–9)

| # | Check | Patient | Result |
|---|---|---|---|
| 4 | "Vertigo" in a diagnosis still stops the draft (a decision, not a bug): just confirm it still does | P4 | [ ] |
| 5 | With BMI unknown: is there a "measure height and weight" item in Ask before approving? Is a floor exercise still given? | P5 | [ ] |
| 6 | Tinea on the feet: is there a feet question? | P2 | [ ] |
| 7 | Pulse on 27 Oct: open the visit history. Is it 97 or 105? Two records that day, or an AI error? | P1 | [ ] |
| 8 | Wall Push-up's why has a BP research line (should be covered by fix 17 C and fix 21) | P1 | [ ] |
| 9 | No line shown twice (provisional line, height, pulse, leg pain, "cough and cold settled" for P3, "drink water" for P5) | All | [ ] |

## 4. Fixes 19–22: quick check (passed on P1–P3 on 3 Dec; P4 and P5 not checked)

- [ ] **P5 main condition:** the "Main condition: …" line in Why this draft; every exercise's why starts with it
- [ ] **P4 main condition:** shown in the condition list, even though the plan is severe
- [ ] **P1:** every why starts with BP; Side Leg Raise in the balance place; the "No balance" line
- [ ] **P3:** balance kept, with "Age 66: …"

## 5. The chat (fix 18 question set)

Ask each question, then check the answer against the side panel or visit history and the "Looked up: …" line. Use **New chat** before each patient.

| Question | Patient | Answer correct? | Looked up the right thing? |
|---|---|---|---|
| "Can he do Glute Bridge?" | P1 (no: BMI 31.2, floor) | [ ] | [ ] |
| "Can he do Glute Bridge?" | P2 (no: tinea) | [ ] | [ ] |
| Same, after crossing out Tinea (then uncross) | P2 (yes) | [ ] | [ ] |
| "What was his BP in September?" | P1 | [ ] | [ ] |
| "Why was Running left out?" | P2 | [ ] | [ ] |
| "Why was Running left out?" | P3 | [ ] | [ ] |
| "What was she on two visits ago?" | P4 | [ ] | [ ] |
| "Why did the draft pick Wall Push-up?" | P5 | [ ] | [ ] |
| "Which balance exercises can he do?" | P3 (age 66) | [ ] | [ ] |

Also check:
- [ ] No answer says "not verified" or "correcting" an earlier answer
- [ ] The AI doesn't call a BP or sugar reading high unless a clinic flag says so
- [ ] Plain text: no `**` or `#` in answers

## 6. Today's changes (8 Dec)

- [ ] **Doctor first:** pick a doctor; the patient list shows "Seen by Dr. <name> (count)", and only their patients
- [ ] **Patient first:** paste a full ID; the doctor is picked, the search box clears, and the patient list shows that doctor's patients
- [ ] **Change doctor:** the search box clears; no other doctor's patients flash up while loading
- [ ] **Chat memory (bug #4):** in one chat, ask "What was his BP in September?", then "And the visit before that?". It still knows what "that" means
- [ ] **Older chat:** click New chat, ask something, then reopen the older chat from the list. Its messages are all there, and a follow-up question there still works
- [ ] Backend log: no "Chat log not saved" or "Chat memory not pruned" lines

---

## Results

| Patient | Assessment | Draft | Passed | Failed / notes |
|---|---|---|---|---|
| P1 | | | | |
| P2 | | | | |
| P3 | | | | |
| P4 | | | | |
| P5 | | | | |
| Chat | — | — | | |
| Today's changes | — | — | | |

When it's done, save the results as `fixes/TEST_RUN_2026-12-08.md`, and update `fixes/17_readable_draft.md` and `fixes/18_agentic_chat.md`.
