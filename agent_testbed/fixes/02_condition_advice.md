# 02. Fixed safety advice per condition, added by code

Manager's IDs: B5, I1, I2, I4 · Size: medium · Status: **built 2026-11-20**

## Problem

The patient's instructions are written by the AI. It picks parts of each
condition's notes, so two patients with the same condition get different
safety lines, and some conditions have no patient advice at all.

## Seen in

- **Skin:** "If the skin is broken or oozing…" in P1 only. P2 has peeling
  skin on both feet ("skin pull out on foot") and didn't get it.
- **Diabetes (P4, P5):** no advice on low sugar, food or feet. Our
  `conditions.csv` note for diabetes has none to give ("Favor lower-impact
  activity; avoid sudden intense exertion"). `research/DIABETES.md` already
  lists it (line 120): eat before exercise, carry something sweet, check
  your feet every day, wear footwear, drink water.
- **Asthma (P2, P3):** no "carry your inhaler". `research/ASTHMA.md`
  (line 100) already says it.
- **All five:** "stop if you feel pain or breathlessness" (I1). Our draft
  prompt tells the AI to write exactly that. Some puffing and mild muscle
  ache are normal during exercise.
- **P4:** "avoid sudden hard effort, choose gentle activity" (I2): from our
  diabetes note. It steers the patient away from the moderate effort that
  helps.
- **P5:** the plan contradicts her doctor's note (I4).

## Change

1. `data/conditions.csv`: a new column `patient_advice`: fixed, plain
   sentences per condition, from our research docs:
   - Diabetes: eat something before exercise, never on an empty stomach;
     carry something sweet and eat it if you feel shaky, sweaty or
     confused; check your feet every day; wear shoes, not loose slippers.
   - Asthma: carry your inhaler; warm up first; stop and rest if you are
     wheezy or tight in the chest; avoid smoke, dust and cold air.
   - BP: don't hold your breath while you exercise; get up slowly.
   - Skin (per fix 01): fungal and dermatitis advice, each complete,
     including "if the skin is broken or oozing, do lighter exercise and
     tell your doctor".
   - Thyroid, back, knee etc.: from their existing notes.
2. `agent/draft.py`: the instructions = the AI's 1–2 general sentences +
   every condition's `patient_advice`, added by code, never shortened by
   the AI. Rules drafts get the same (fixes `EXERCISE_WHY_NOTES.md` #6:
   no more "Starter plan built from the safety rules for: …").
3. One fixed warning line for everyone (I1): "Some puffing and mild muscle
   ache are normal. Stop and phone your doctor if you get chest pain or
   tightness, feel faint or dizzy, or are breathless and it doesn't settle
   with rest."
4. Effort in plain words (I2): "Walk at a pace where you can talk but not
   sing." Remove "avoid sudden intense exertion" from the diabetes and BP
   patient text (it stays as a note for the doctor).
5. Draft prompt (I4): "Read the latest patient_instructions in the record.
   Never contradict the doctor's own advice."
6. Tests: two diabetes patients get the same safety lines; P2-style
   record gets the broken-skin line; the warning line is always present.

## Done when

Two patients with the same condition get the same safety lines, and every
diabetes and asthma plan has its advice.

## Built (2026-11-20)

- `data/conditions.csv`: new column `patient_advice` for every supported
  condition with its own risks (from `research/DIABETES.md`, `ASTHMA.md`,
  `HYPERTENSION.md`, `JOINT_AND_BACK_PAIN.md`, `SKIN.md`, `THYROID.md`).
  The skin advice moved there from `notes`; `notes` stay for the doctor
  and the assessment AI. "Carry your inhaler" is in (agreed: advice, no
  medicine named). `store/models.py`, `store/seed.py`: the column.
- `agent/draft.py` → `patient_instructions()`: opening (AI, or a fixed
  one for rules drafts) + "Walk at a pace where you can talk but not sing"
  (with a walking-type exercise) + each condition's advice (a sentence two
  conditions share is written once) + the warning line, one per line.
  Rules drafts no longer say "Starter plan built from the safety rules…".
- `patient_profile()`: `doctor_instructions` (the latest prescription's
  note, up to 1,500 characters) for the draft AI; the AI no longer gets
  the condition notes.
- `agent/prompts.py` (DRAFT): the AI writes 1–2 opening sentences only and
  never contradicts the doctor's note.
- `frontend/src/AgentPanel.jsx`: the doctor's instructions box is taller
  (8 rows).
- Tests: `tests/test_patient_advice.py` (10 new); 415 pass.

To see it on screen: restart (or push), then "Generate again".

