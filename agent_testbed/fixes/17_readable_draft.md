# 17. A shorter, readable draft (new changes, 30 Nov 2026)

Noted from the P1 draft (6959e408) on 30 Nov. **Built 1 Dec 2026** (A–F; see
"Status 2026-12-08" below for the on-screen check).

The doctor reads the draft in a minute or two between patients. Today
several parts are too long, repeat each other, or use our own terms.

## Status 2026-12-08

**A–E checked on screen on P1, P2, P3, P5: passed** (`TEST_RUN_2026-12-08.md`). F passed on 2 Dec. Open from the run: the draft names only the first rule that left an exercise out (open item 1 there).

## Resume here (status at end of 1 Dec)

**All parts built (E in part); nothing tested on screen since the last
changes.** Next: restart the backend, test F on P2 then P1, then the full
P1–P5 retest. The day's summary and next steps:
`../WORK_SUMMARY_2026-12-01.md` (section 6).

| Part | What | Status |
|---|---|---|
| A | "Ask before approving": rules pick, AI merges and words | **Built 2026-12-01** (see "A: built" below). Checked read-only with the AI on P1 and P5; not yet seen on screen |
| B | "Why this draft": a few plain points | **Built 2026-12-01** (see "B: built" below). Checked read-only with the AI on P1, P2, P5; not yet seen on screen |
| C | Each exercise's "Why": AI writes it per condition | **Built 2026-12-01** (see "C: built" below). Checked read-only with the AI on P1, P2; not yet seen on screen |
| D | Dose as one plain sentence ("10 min a day, 5 days a week") | **Built 2026-12-01** (screen only, `DoseRow` in `AgentPanel.jsx`): "[10] min a day · [5] days a week · up to 45 min"; "[2] rounds of [5]"; "[2] × hold [10] sec, each side"; no "sets" box for 1-set exercises; "usual max 1 × 45" became "up to …" (the rules' limit; above it a warning) |
| E | Effort as a colour label (Easy / Moderate / Hard), no "How hard:" | **"How hard" removed** from the doctor's card 2026-12-01 (the patient still sees it). Colour label not built: decide later if wanted |
| F | Condition buttons: cross out a cured condition, its exercises come back | **Built 2026-12-01** (see "F: built" below). Tests only; not yet seen on screen (needs a backend restart) |

Suggested order: A, B, C (backend and AI), then D, E (screen), then F
(screen and backend). Retest P1–P5 after all.

Also still open from `TEST_RUN_2026-11-30.md`: items 4–9 (vertigo rule,
BMI question, feet question, P1 pulse 105, Wall Push-up BP line, duplicate
lines). Several of them (5, 6, 8, 9) are covered by parts A and C here.
Items 1–3 are built but not yet seen on screen (restart the backend,
"Generate again" for P1, P3, P4).

How the app does these parts today:
- Ask list: `ask_first()` in `backend/agent/draft.py` (around line 335),
  questions from `backend/data/ask_before_approving.csv` and the cards
  (`backend/data/condition_cards.csv`).
- Exercise "Why": `_why()` in `backend/agent/draft.py` (around line 115),
  research lines in `backend/data/exercise_benefits.csv`.
- The plan panel: `frontend/src/AgentPanel.jsx` ("How hard", "+ Add an
  exercise" around lines 295–325).

## A. "Ask before approving": rules pick, the AI merges and words

**Want:** only questions that fit this patient's conditions and this
draft. Cut the unwanted ones, merge the overlaps, keep them short.

### What we saw (P1, 14 items)

| # | Item | What's wrong |
|---|---|---|
| 1 | Provisional draft… | Not a question; also in "Why this draft" |
| 2 | Hands sore or cracked? (Wall Push-up) | Fine, but only useful when Wall Push-up is in the draft |
| 3 | Boil, pus or spreading redness? | Overlaps #10 |
| 4 | Chest pain, breathlessness or dizziness when active? | Fine: the main safety question |
| 5 | Pain in the legs when walking? | Overlaps #11 (the record already shows leg pain) |
| 6 | How much do they walk a day now? | Overlaps #7 |
| 7 | Can they walk 10 minutes without stopping? | Overlaps #6 |
| 8 | Get down to the floor and up? | The draft has no floor exercise |
| 9 | Any home BP readings? | Fine |
| 10 | Skin broken or oozing? | Overlaps #3 |
| 11–13 | "From the record": leg pain, height, pulse | The full concern text copied again |
| – | Do they smoke? | Our rules never use the answer |

### Why it happens

`ask_first()` joins four sources: a card's missing-reading question, the
fixed questions in `ask_before_approving.csv` (by group: everyone, age
60+, BMI 30+, women 18–49, each condition), the skin card's questions,
and every concern that says "please ask" or "please check", copied in
full. The provisional line goes on top. Only exact duplicates are
removed. Nothing looks at the exercises in the draft, and nothing merges
two questions that say the same thing in different words.

### Agreed approach (30 Nov): the rules pick, the AI merges and words

Not the AI alone: before fix 11 the AI wrote the "missing" list and it
changed from draft to draft (two diabetes patients got different
questions; pregnancy was sometimes missed). So:

1. **Code builds the full list** as today (CSV, cards, concerns, a
   missing reading). The provisional line is no longer in it (it stays
   in "Why this draft").
2. **The AI tidies it for this patient,** in the same AI call that picks
   the exercises (no extra call):
   - merges overlaps ("How much do they walk a day now: can they manage
     10 minutes without stopping?");
   - shortens the "From the record" items to one question ("Which height
     is right: 158 cm or 165 cm?"); the full text stays in Concerns;
   - drops questions that don't fit this draft (the floor question with
     no floor exercise; the hands question with no Wall Push-up);
   - may add one or two of its own if the record calls for it.
3. **Code checks the AI's list:**
   - The must-keep questions are never dropped. If the AI leaves one out,
     code puts it back (in its CSV wording): chest pain, breathlessness
     or dizziness; pregnancy (women 18–49); sugar tablets or insulin;
     reliever inhaler; a condition card's missing reading ("order a
     fasting sugar or HbA1c"); repeat BP (one reading only); back pain
     red flags. The list is to confirm when building; a "must keep"
     column in `ask_before_approving.csv` would mark them.
   - Every number must be in the patient's data (the same number check
     as the "Why" lines).
   - A limit on the length (e.g. at most 10 questions, each one short).
4. **AI down (rules draft):** the code's list is shown as it is: longer,
   but complete.

### P1 with this approach (about 8 instead of 14)

1. Chest pain, breathlessness or dizziness when active?
2. How much do they walk a day now: can they manage 10 minutes without
   stopping?
3. Leg pain when walking? (Muscle pain in the legs noted 14 Jul.)
4. Which height is right: 158 cm or 165 cm? (BMI 31.2 or 28.7)
5. Pulse 90+ at 5 visits: any known cause?
6. Any home BP readings?
7. Any broken or oozing skin, boil or pus?
8. Hands sore or cracked? (Wall Push-up puts weight on them.)

### Still to decide (small)

1. **Smoking:** cut it, or keep it only for BP and diabetes patients?
2. **Leg pain for everyone, or only when the record shows it?** It is a
   check for poor blood flow in the legs, so it is useful for everyone;
   the AI would merge it with the record's leg pain when there is one.
3. **When the doctor adds or removes an exercise by hand,** the list made
   at draft time may no longer fit (e.g. adds Wall Push-up: no hands
   question). Suggested: keep the draft-time list for now; "Generate
   again" makes a new one.

### A: built (1 Dec 2026)

Decided 1 Dec: smoking cut; leg pain asked of everyone (the AI merges it
with the record's leg pain); a doctor's hand edit keeps the draft-time
list ("Generate again" makes a new one); the floor question stays always
(it is only asked at 60+ or BMI 30+, where the rules already leave floor
exercises out: it lets the doctor add them back, manager's R1, R2).

How it works:

- **Data:** two new columns in `ask_before_approving.csv` and
  `condition_cards.csv`. `keep` = yes: a must-keep question (chest pain,
  pregnancy, sugar tablets, reliever, back red flags, every missing-reading
  card, the back and knee cards). `only_if`: shown only when the draft has
  such an exercise (today only the hands question:
  `activity_type=wall_pushup`). An unknown `only_if` is ignored with a
  warning, so the question is shown. "Do they smoke?" removed.
- **Code** (`agent/draft.py`): `ask_items()` builds every question as
  before; the provisional line is no longer in the list (it stays in "Why
  this draft").
- **Must-keep** questions (and a repeat BP) never go to the AI: they are
  shown first, in their CSV wording. The AI is told they are already asked.
  (A small change from point 3 above: simpler, and a must-keep question
  can't be weakened by rewording.)
- **The AI** gets the other questions numbered, in the same call that
  picks the exercises, and returns its list, each item with the numbers it
  replaces. `only_if` questions aren't sent: code decides them.
- **Code checks** (`tidy_asks()`): a question the AI didn't cover comes
  back as it was; an AI line with a number not in its source questions (or
  the patient's age or BMI), or over 200 characters, is replaced by its
  sources; at most 2 questions of its own (numbers checked against all the
  questions), and only those are cut to stay within 10. Ours are never cut.
- **AI down** (rules draft) and doctor drafts: the code's list
  (`rules_asks()`), must-keep first, `only_if` applied.

Tests: `tests/test_ask_list.py` (20); 611 pass.

**After the on-screen check (1 Dec):**
- Medicine questions from the AI (P2: liver tests during antifungal
  treatment) are fine: the user decided to leave them.
- Height (P2): the AI kept 2 of 4 heights (159 or 160 cm), and P2's
  heights change no BMI rule. Now the height is asked only when a BMI rule
  depends on it (`agent/routing.py` `_height_concerns()`: otherwise the
  concern ends "No BMI rule changes with it." and stays in Concerns), and
  code writes the question with every height (`height_question()`; never
  sent to the AI): "Which height is right: 158 cm or 165 cm? (BMI 31.2 or
  28.7: the BMI 30 rules depend on it.)". Tests: 3 more in
  `tests/test_ask_list.py`, 1 in `tests/test_low_bp_underweight.py`; 615
  pass. Checked read-only with the AI: P1 has the question, P2 has none.

Read-only check with the AI (1 Dec, in-memory copy of our CSVs, nothing
written):

- P1: 12 → 9. Chest pain; leg pain (merged with the record's 14 Jul leg
  pain); "How much do they walk a day, and can they walk 10 minutes";
  floor; home BP; "boil, pus, spreading redness, or broken or oozing skin";
  "Which height is right: 158 cm or 165 cm?"; pulse 90+ at 5 visits: cause?;
  hands (Wall Push-up in the draft). The AI's own question on the 71 kg
  weight was dropped (its numbers aren't in the questions; the weight slip
  stays in Concerns).
- P5: 9 → 9 (nothing overlaps). The AI added "10 minutes" to the walking
  question; the number check put the original back.

## B. "Why this draft": a few short points about this patient

**Want:** a few plain points that say why this plan suits this patient's
conditions. No technical text; short enough to read at a glance.

**Seen in P1:**
- "BP 138/90 (average of 3 readings, 2026-09-17 to 2026-10-27)" written
  out three times.
- Research numbers ("4-5 mmHg", "about 5 mmHg in trials (mixed evidence)")
  in the summary.
- Our own terms: "safety rules", "holding exercises", "reviewed starting
  doses", "research benefits".
- The provisional line again.

**Idea (to agree):** 3–5 points, for example:
- BP a little above target (138/90): walking and leg strength to bring it
  down; no holding exercises (Neck Hold, Wall Sit) or running.
- Obesity (BMI 31): low-impact exercises, easy on the joints.
- Tinea: walk at a cool time of day to limit sweat.
- Starts at 50 min of walking a week, building to about 150; review after
  4 weeks.

The full details (readings, research, rules) stay available, not in the
summary.

### B: built (1 Dec 2026)

Agreed 1 Dec: the summary says **why the draft is what it is**: which
conditions it is for, a point on what each one changed, and the concerns,
saying plainly that concerns don't change the exercises (code never uses
them to pick exercises; they are questions for the doctor).

P1 (read-only check with the AI, 1 Dec):

```
Provisional draft: the latest visit was 35 days ago (2026-10-27), so the record may be out of date.
This draft is for: BP above target (average 138/90 of 3 readings), Obesity, Fungal skin infection (tinea).
- BP above target: The plan keeps effort moderate, and neck hold, wall sit and running were left out because they raise blood pressure.
- Obesity: Walking is the core of the plan, with balance and strength work added at a moderate effort suited to this patient's body weight.
- Fungal skin infection: Walking is allowed, but it is set for a cool time of day to limit sweat that keeps the skin damp.
Also noted: leg muscle pain (2026-07-14), general weakness (2026-07-10, 2026-07-20), a pulse of 90 or above at 5 visits, BP at or above the 140/90 target at the latest visit. These don't change the exercises; check them before approving.
Dose: walking starts at 50 minutes a week, building to about 150 (the amount the research is based on); review 28 days after approval.
```

How it works (`agent/draft.py` `why_this_draft()`):
- **Code gives the facts:** the conditions as the rules decided them,
  what each reading or the age / BMI rules left out
  (`store/plans.py` `candidates_detail()`: one group per reason, with
  the exercise names), the concerns (not "Medicine:" ones), the dose.
- **The AI writes** (same call as the exercises): `points`, one per
  condition (code + one sentence), and `noted`, at most 4 concerns in a
  few words. The old free-text `reason` is gone.
- **Code checks:** a point only for a real condition code, one each,
  under 300 characters, every number from the facts (names, leave-out
  lines, age, BMI); a point that fails is dropped. A leave-out no point
  names is shown as its rule line ("Holding exercises… Left out: Neck
  Hold, Wall Sit."). `noted`: numbers from the concerns only; more than 4
  items → the first 4 "and more under Concerns" (P1's AI listed 12);
  fails → "Also noted: N concerns for you under Concerns."
- **Code writes:** the provisional line (short), "AI draft not used"
  (rules draft), "This draft is for", "Also noted … These don't change
  the exercises", "Dose", and the screening note last.
- **Details** (new column `plan_proposals.reason_details`, added at
  startup): the full rule lines with readings and dates, the doses line
  (AI drafts), "Exercises chosen by the safety grid for" (rules drafts).
- **Screen** (`frontend/src/AgentPanel.jsx`): "Why this draft" open, a
  folded "Details" under it, both as bullet points like "Ask before
  approving" (one per line, `Bullets`; asked 1 Dec). Doctor drafts
  unchanged.

Tests: `tests/test_why_this_draft.py` (15); 6 older tests changed to the
new wording; 630 pass.

Seen in the check, to watch: the AI's wording may add a reason
("because they raise blood pressure"); no research numbers got through.

**After the on-screen check (1 Dec, P1):**
- The AI wrote "holding exercises were left out" without the names, so
  the full BP line came back with its reading. Now the prompt asks for
  every exercise by name, and an unnamed leave-out is added in short:
  "Also left out: Neck Hold, Wall Sit (see Details)." (rules drafts, with
  no AI points, keep each line with its reason).
- "Tinea: no exercises were left out" was wrong: the grid avoids Dead
  Bug, Glute Bridge, Seated Hamstring Stretch and Side-Lying Thigh Stretch
  for it, and the AI didn't know. The grid's "avoid" per condition are
  now facts too ("Not advised for …", `candidates_detail()`), and in the
  details. Rechecked read-only: the tinea point names all 4; the BP point
  names Neck Hold, Wall Sit and Running. 632 tests pass.
- (Later, P1 on screen) "Also noted" listed the clinic flag "BP at/above
  140/90 target", which only restates the BP condition: the prompt now
  says to leave such concerns out (prompt only). The weight slip ("Please
  check the weight", fix 16a) is now asked before approving too
  (`_ASKS` in `agent/draft.py`); the AI shortens it ("Was the 71 kg on
  2026-07-10 a recording slip or a real change?"). 651 tests pass.

## C. The "Why" under each exercise: what it does for this patient

**Want:** a short line saying what the exercise does for this patient's
condition ("for your BP, this…"), not fields copied from our CSV files.

**Seen in P1:**
- Standing on One Leg: "No research line for this patient's conditions;
  chosen by the safety rules." That is our internal note, not a reason.
- Make a Fist: no "Why" at all.
- Wall Push-up: a general line, nothing about BP or weight.
- Walking: "to help the damp-skin tinea" is awkward wording.

**Agreed approach (30 Nov):** the AI writes every exercise's "Why" from
the patient's data, our research lines and its own general knowledge. It
says what the exercise gives for each of the patient's conditions it
helps, most important first. This replaces the fixed lines and the
internal note ("No research line… chosen by the safety rules").

- Claims backed by our research are fine, with its numbers ("lowers
  resting BP by about 4-5 mmHg").
- Where we have no research line, it explains in general terms, with no
  numbers and no "cures" or "prevents".
- It names only the patient's real conditions (from the assessment).
- One or two short sentences.
- Code keeps the number check (every number must be in our research or
  the patient's data); a line that fails is replaced with a plain one.

Example for P1:
- Wall Push-up: "For BP: strength work with movement lowers resting BP
  by about 4-5 mmHg alongside walking. For weight: keeps arm and chest
  muscle while he loses weight."
- Standing on One Leg: "With extra weight, balance gets harder; this
  keeps him steady on his feet while he walks more."

Changes the plan C rule ("our research is the only source of facts",
`EXERCISE_WHY_NOTES.md`). Today the AI may write a line only when we have
a research line, and the check catches only invented numbers: P1's Wall
Push-up does have a BP research line, but the AI wrote "Builds arm and
chest strength…" and it passed. So the prompt must ask for the
conditions by name, and the check must want at least one of the
patient's conditions named (or a plain purpose when none fits).

Facts found 30 Nov: `exercise_benefits.csv` has no rows for obesity, and
none for balance or Make a Fist with BP. Also check why Make a Fist is
in P1's plan (it has a line only for hand pain).

### C: built (1 Dec 2026)

Decided 1 Dec: the "Why" stays for the doctor only (the patient sees
name, dose, how often, how hard, rest, note and steps; a patient line
is for later); parts per condition; obesity left to the AI's general
words (no `exercise_benefits.csv` rows for it yet).

- **The AI** returns `parts` per exercise: {condition code, one
  sentence}, one per condition it helps, most important first. Each
  option's research lines are labelled by code ("EVIDENCE
  bp_controlled: …") so a part is tied to its own line.
- **Code checks each part** (`agent/draft.py` `why_parts()`): one of the
  patient's conditions (never a concern), once each; every number from
  that condition's research line for that exercise
  (`benefit_by_code`, `store/plans.py`) or the patient's age / BMI; no
  claim words (cure, prevent, treat, reverse, heal); at most 200
  characters. Shown as "For BP: … For Obesity: …".
- **Nothing passes:** our research line, else the plain line of its part
  of the plan ("Balance: trains steadiness on the feet."). The internal
  note "No research line…; chosen by the safety rules" is gone, also in
  rules drafts; the core's line is "The main exercise of the plan."

P1 (read-only, 1 Dec):
- Wall Push-up: "For BP: strength exercise with movement lowers resting
  BP by about 4-5 mmHg, and it works the arms and chest. For Obesity:
  builds upper-body muscle that supports daily movement as weight
  changes."
- Standing on One Leg: "For Obesity: works the hip and ankle muscles
  that keep the body steady as weight changes."

Tests: `tests/test_exercise_why.py` (10); 661 pass.

**Shortened the same day** (P1 on screen: "the doctor won't read that
much"): each part is a few words (at most 8 in the prompt, 70 characters
in code), short labels (`WHY_LABELS` in `store/plans.py`: BP, Weight,
Tinea, Skin, Knee, Back…), joined with " · "; with no checked part, the
short plain line, not our research sentence (also in rules drafts).
P1 now:
- Walking: "BP: walking lowers resting BP about 4-5 mmHg · Weight: burns
  energy for weight loss · Tinea: cool-time walks limit sweat on skin"
- Standing on One Leg: "Weight: steadier balance while body weight is
  higher"
662 tests pass.

To watch: P2 fell back to a rules draft once in 4 runs (reason not
captured; on screen it is the first line of "Why this draft"); and the AI
sometimes writes filler parts (P2: "For Fungal skin infection: done
standing, so it needs no floor work").

## D. The dose: one plain line per exercise

**Seen:** Walking shows "1 / sets × / 10 / min / 5 / days a week / usual
max 1 × 45", each on its own line. It reads like "1 rep, 10 sets, 5 min".
"Sets" means nothing for walking, and "usual max" doesn't say it is the
build-up target.

**Want:** one sentence per exercise, by type (numbers still editable):

| Type | Shown as |
|---|---|
| Minutes (Walking) | **10 min a day, 5 days a week** (50 min a week). Build up to: 45 min a day |
| Count (Sit to Stand) | **2 rounds of 5, 3 days a week**. Build up to: 3 rounds of 12 |
| Hold (Standing on One Leg) | **Hold 10 sec each side, 2 times, 3 days a week**. Build up to: 30 sec, 3 times |
| Breathing | **5 min a day, every day**. Build up to: 15 min |

No "sets" box for walking and breathing. Display only: doses and rules
unchanged.

## E. Effort as a colour, not "How hard:"

**Want:** remove the "How hard: …" line. Each exercise gets a coloured
label by effort: **Easy**, **Moderate**, **Hard**. From the exercise's
intensity (`activity_taxonomy.csv`: light, moderate, vigorous).

To decide: the colours (e.g. green, amber, red). The effort text ("a pace
where you can talk but not sing") still matters for the patient: it stays
in the patient instructions, and can show when the doctor hovers on the
label.

## F. Condition buttons: the doctor can cross out a cured condition

**Seen:** "+ Add an exercise" is one list with the status in brackets
("Name (modify)", "Name (not advised)", "Name (avoid)"). The doctor
can't see which condition left an exercise out, or bring it back when
that condition has gone.

**Want:**
- One button per condition of the patient, saying what it left out.
  P1: "BP above target: Running, Neck Hold, Wall Sit left out".
- If a condition is cured, the doctor crosses it out. The rules run
  again without it, and its exercises come back into the list, unless
  another condition still leaves them out.
- "+ Add an exercise" shows only exercises the patient can do. No "not
  advised" or "avoid" in the list: the condition buttons explain those.

(Replaces the first idea for F: the list in coloured sections.)

**Agreed (30 Nov), all five as written:**
1. **"Modify" exercises stay in the list,** shown with their change
   (e.g. "use a chair with armrests"): they are allowed.
2. **Where a cross-out applies.** The record still has the condition,
   so "Generate again" would bring it back. It applies to
   this draft only, and is saved with the plan (who crossed out what,
   and when) so it is visible later.
3. **Leave-outs that aren't conditions** ("No BP reading in 90 days:
   holding exercises left out") can't be crossed out. The doctor adds a
   reading instead.
4. **Serious conditions** ("doctor must write", e.g. P4's vertigo) can't
   be crossed out with one click, or the safety rule is bypassed.
   Only conditions the AI may draft for can be crossed out.
5. **The doctor's warning.** Crossing out a condition that is recent in
   the record (P1: tinea at the last visit) shows the small warning we
   already use for doctor edits. No note needed.

### F: built (1 Dec 2026)

Agreed 1 Dec (refines the 5 points above): "crossed out" means **the
condition is no longer active for this patient**. It is remembered for
the patient (not one draft), until a doctor uncrosses it or a later visit
records it again.

1. **Buttons** above "+ Add an exercise" (`ConditionButtons` in
   `AgentPanel.jsx`): per condition, what the grid leaves out ("avoid")
   and "Cross out (no longer active)" / "Uncross". A "refer" condition is
   locked. What the readings and missing-reading cards leave out is
   listed apart and can't be crossed out (a new reading changes it).
2. **Saved** in the temp DB, table `agent_tmp.crossed_conditions`
   (created by hand in Supabase on 1 Dec; model `CrossedCondition`): one
   row per action (crossed / uncrossed, by a doctor or 'auto', note,
   time); the latest row per condition is its state
   (`store/crossed.py`). Endpoints: `GET /patients/{id}/conditions`,
   `POST /patients/{id}/crossed`.
3. **Dynamic:** crossing out or uncrossing refreshes the exercise list
   and the warnings at once: a crossed-out condition doesn't count for
   `/exercises` or `/plans/check` (its card still does: `card_codes`).
   The list shows the allowed exercises first ("modify" with its
   change), the rest folded under "Other exercises (a warning if
   added)" (doctor edits only warn, never block).
4. **Next "Generate again":** the exercises are chosen without the
   crossed-out condition (the grid, the AI's options, the checks, the
   AI's why parts); "Why this draft" has one line for it ("Tinea: crossed
   out by Dr X on 1 Dec; not used to choose exercises."); everything else
   keeps it: the assessment (shown struck through), "This draft is for",
   "Ask before approving", the patient's advice.
5. **Back on its own:** a visit **after the latest cross-out date** that
   records the condition makes it active again (an 'auto' uncrossed row,
   written when a draft is generated); the button says "Tinea recorded
   again on …: crossed out no longer applies". Cured again: the doctor
   crosses it out again; only visits after that new date count.
6. **Small warning** when the crossed-out condition was recorded in the
   last 90 days ("⚠ Recorded 35 days ago (2026-10-27)"). No note needed.
7. **History:** the crossed-out list is saved with each draft and with the
   approved plan (`crossed_out`, columns added by hand on 1 Dec).

Tests: `tests/test_crossed.py` (12); 674 pass.

## Order

A, B, C one at a time: explain first, then build on the go-ahead. D, E
are screen changes (`frontend/src/AgentPanel.jsx`) and can go together.
F needs the backend too (running the rules again without a condition).
Retest on P1–P5 after all.
