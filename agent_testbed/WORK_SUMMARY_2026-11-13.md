# Work summary, 13 November 2026

## In short

Today we checked the agent on patients who visit the clinic often, and fixed
what that showed:
- **The rules now read every visit, not just the latest 10.** One patient
  with 22 visits had tingling in her legs at visits 17 and 19; the agent
  missed it before. Now it's caught.
- **How long things count is now set in one file** (`time_windows.csv`): an
  injury, surgery or pregnancy, a complaint, and each reading (BP, sugar,
  Hb, SpO2, pulse). Values are POC values from research, to adjust with the
  doctor.
- **Three gaps closed:** kidney disease written in a diagnosis, low BP, and
  underweight. All three now reach the doctor.
- **The app is deployed** (Render for the backend, Cloudflare for the
  screen) and updates itself on every push.

As always, **nothing reaches a patient until a doctor approves the plan**.
All new values are marked "POC, to confirm with the doctor".

## 1. Frequent visitors: 11 new test patients

A colleague sent 11 patients with many visits (10 to 22 each): 10 tagged
high BP, 3 of them also diabetic, and 1 with asthma. We read their records
(below); they became the examples for the new rules.

For testing, "Round 2" in `TESTING_CHECKLIST.md` (#29–33) uses 5 patients
from the colleague's dashboard instead, picked to test today's visits and
time-window changes (e.g. bdbdc1f3: tingling at visit 13 of 23).

What we noticed when reading their records:
- **Two tags don't match the record.** 37b5963f is tagged hypertension but
  her record has only a skin infection; da9e4d64 has diabetes but no
  hypertension recorded. To check with the colleague.
- **Most of them are complex** (heart, chest pain, nerve problems, high BP),
  so most should go to the doctor.
- **They showed three gaps in our rules** (section 2) and **a gap in how many
  visits we read** (section 3).

## 2. Three gaps closed

| Gap | Example | What we did |
|---|---|---|
| **Kidney disease (CKD)** written in a diagnosis was not caught. It was caught only when recorded in the formal condition list | 7673431d: "HT with CKD" | "CKD", "chronic kidney disease", "kidney disease" and "renal failure" now send the patient to a doctor. This only makes the rules stricter |
| **Low BP**: we only had limits for high BP | 343bdbdc: 81 years, BP 85/63 | Below 90/60: no floor exercises (getting up from the floor drops BP most) and nothing vigorous; "rise slowly, drink water". Not a stop on its own. The clinic's "low BP" flag and a "hypotension" diagnosis show to the doctor |
| **Underweight**: no rule at all | 4 patients with BMI 17–18 | BMI below 18.5: a note to the doctor ("check for weight loss or illness"), nothing vigorous, strength and balance exercises first. Below 16: the doctor writes the plan |

Sources for all of these are in `research/SOURCES_LOW_BP_UNDERWEIGHT_CKD.md`.
Low BP and underweight need the doctor's sign-off (`QUESTIONS_FOR_DOCTOR.md`
1b and 5.4).

## 3. Visits: the rules now read all of them

**Problem:** the agent read only the patient's **latest 10 visits**. Many
patients have two or three visits on the same day, so 10 visits can cover
only 2 months. Example, 0e9a6d9b (65, 22 visits):

| Visits | Read before? | What's in them |
|---|---|---|
| Latest 10 (6 Aug → 6 Oct) | Yes | Knee arthritis, knee injury, neck nerve problem, giddiness |
| Older 12 (19 May → 6 Aug) | **No** | **Tingling in hands and legs**, burning in the legs, spine and hip problems |

**What we did:** the rules (our backend code, no AI) now read **every
visit**. Each finding still has to be recent enough (section 4).

**Result for 0e9a6d9b:** tingling is now caught, and her spine, hip and
back problems are found. She was already sent to the doctor for other
reasons, so the decision didn't change, but the reasons are now complete.
For another patient, a missed warning sign could have meant an AI plan
instead of a doctor.

**The AI still reads the latest 10 visits.** We measured it: a visit is
about 105 tokens (35–55 words). Sending every visit would roughly double
that part for frequent visitors. The AI doesn't need them: the rules, which
decide safety, now read everything.

## 4. Time windows: how long things count

**Problem:** some things should stop counting after a while. One patient's
injury from 105 days ago still counted as "fresh" and made him severe. And
every reading counted for 90 days, though some go out of date much faster
(an SpO2 taken during a fever two months ago says nothing about today).

**What we did:** one file, `backend/data/time_windows.csv`, now holds every
window. To change one, edit the number and restart: no code change.

| What | How long it counts | Why (POC, from research) |
|---|---|---|
| Fresh injury, sprain | 90 days | Soft tissue keeps healing for months; bad sprains take 8–12 weeks |
| Recent surgery | 90 days | Heavy and core work usually resume about 12 weeks after major surgery |
| Pregnancy | 365 days | The rest of the pregnancy plus about 12 weeks after the birth |
| Every other diagnosis | However old | Long-term conditions (arthritis, BP, diabetes…) |
| Complaints, warning signs | 183 days (6 months) | As before |
| **SpO2, pulse** | **30 days** | Change within days (fever, cold, pain) |
| **BP, sugar** | **90 days** | Change over weeks |
| **Hb** | **180 days** | Changes slowly, over months |

- A lab result from an uploaded report counts the same as a reading taken
  at the visit.
- Readings now come from **every visit's** vitals, so an Hb from 5 months ago
  counts even for a patient who visits often.
- The doctor's "include older readings" option still works and can only
  make a plan stricter.
- **Nothing disappears silently:** anything left out as too old is shown to
  the doctor ("Not counted, too old: …").
- **The AI follows the same windows:** it is told them, and any AI finding
  older than its window is thrown away.

**Example:** 035a8857's injury from 108 days ago no longer counts. He still
goes to the doctor, because of his high BP.

## 5. What the backend does and what the AI sees

| | Backend rules (no AI) | AI |
|---|---|---|
| Visits | **All visits** | Latest 10, in full |
| Readings | All visits, each within its window | The vitals inside those 10 visits |
| Decides | Conditions, warning signs, severity, which exercises are allowed, all doses | Describes the problem; may add a condition or raise severity; picks and orders exercises from the allowed list; answers the doctor's questions |
| Can it make things less safe? | — | **No.** It can't remove a condition, lower severity, add an exercise outside the list or set a dose. A wrong quote or an out-of-window finding is thrown away |

## 6. Deployment

- **Backend on Render, screen on Cloudflare.** Both are connected to GitHub
  (branch `testbots`) and update automatically on every push. No extra
  pipeline needed.
- Checked live: the backend is up and reads the Patient Intelligence API,
  the screen loads, and the two are allowed to talk to each other.
- The free Render plan sleeps when idle: the first request after a break
  takes about a minute.

## 7. The Patient Intelligence API

- The timeline gives **every visit** (good).
- `/summary` → `visits` still gave **only the latest 10** when checked today
  (0e9a6d9b: 10 of 22). That's the only place **emergency and referral**
  flags come from, so an older emergency visit is not seen. The colleague
  says she sends all visits; we'll show her this example.

## Checks

- **259 automatic tests pass** (209 this morning; 50 new today for the new
  rules, all visits and the time windows).
- The screen builds without errors.
- Today's checks only **read** patient records from the API. No AI was used
  and nothing was written.

## Questions for the meeting

1. **The time windows** (section 4): are the numbers right? Especially
   SpO2 and pulse at 30 days, injury and surgery at 90, pregnancy at 365.
2. **"Under control"**: should BP, sugar and asthma control use the same
   windows? Today they use the latest reading however old (safer, but
   inconsistent: one patient showed "no BP reading in 90 days" next to "BP
   not under control").
3. **Low BP and underweight** (section 2): sign-off of the new rules.
4. **Kidney disease**: KDIGO 2024 recommends 150 minutes a week of moderate
   activity for people with CKD. Should we research covering stable CKD
   instead of always sending it to the doctor?
5. **Dizziness repeated**: with all visits read, a patient who had
   giddiness at 7 visits shows it 7 times in the reasons. Merge into one
   line?

## Next

- Push today's work (the visits and time-windows changes are not live yet).
- Test the 5 Round 2 patients (`TESTING_CHECKLIST.md`, #29–33).
- Ask the colleague to send every visit in `/summary` (emergency and
  referral flags).
- Adjust the windows and rules after the meeting.
