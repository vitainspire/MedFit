# 01. Split "Skin problem" into fungal infection and dermatitis

Manager's IDs: B4, I4 · Size: small · Status: **built 2026-11-20**

## Problem

One condition, `skin_condition` "Skin problem (eczema, fungal infection)",
covers diseases that need opposite advice:

- Fungal infection (tinea): keep dry, no cream unless prescribed, don't share towels.
- Dermatitis / eczema: put on moisturiser after washing; it isn't catching.

The AI picks which advice to give. It got it wrong for P5.

## Seen in

- **P5** (allergic contact dermatitis, "ACD"): got fungal advice ("dry well,
  do not share your towel", no moisturiser). Her doctor's own note (in
  Marathi) says: use mild moisturising soaps and put moisturiser on damp
  skin within 2–3 minutes of bathing. **The plan contradicts the doctor.**
- **P1, P2** (tinea): the label says "eczema", which neither has.

## Change

1. `data/conditions.csv`: replace `skin_condition` with two codes
   (both `supported`):
   - `skin_fungal`: "Fungal skin infection (tinea)", with the fungal advice
   - `skin_dermatitis`: "Dermatitis or eczema", with the moisturiser advice
2. `data/condition_aliases.csv`: tinea, fungal infection, ringworm →
   `skin_fungal`; eczema, dermatitis, LSC, lichen simplex, psoriasis →
   `skin_dermatitis`. Add `acd` (allergic contact dermatitis) → `skin_dermatitis`.
3. `data/safety_grid.csv` and `data/exercise_benefits.csv`: copy the 33
   `skin_condition` rows to both new codes (same verdicts today; fix 13
   may change floor exercises for fungal).
4. The condition name shows the recorded wording, e.g. "Fungal skin
   infection (tinea)" with the evidence quote "Tinea".
5. Tests: P5-style record ("ACD") → `skin_dermatitis`, advice has
   moisturiser and no "don't share towels"; "Tinea" → `skin_fungal`.

## Done when

- P5's draft says to moisturise and has no infection wording.
- P1 and P2 read "Fungal skin infection (tinea)".

## Built (2026-11-20)

- `data/conditions.csv`: `skin_fungal` "Fungal skin infection (tinea)" and
  `skin_dermatitis` "Dermatitis or eczema", each with complete advice from
  `research/SKIN.md` (both keep "if the skin is broken or oozing…").
- `data/condition_aliases.csv`: 9 wordings moved; new `acd` and
  `dermatophytosis`. Psoriasis → dermatitis (moisturise).
- `data/safety_grid.csv`: 33 rows per code (Running "modify", with its own
  note per code); `data/exercise_benefits.csv`: 3 lines per code.
- `agent/prompts.py` (DRAFT): no more "give only the eczema or the fungal
  part"; never add advice from a condition the patient doesn't have.
- Tests updated and added; 405 pass.
- Checked on the real records (rules only): P1, P2 → `skin_fungal`;
  P5 ("ACD, telogen") → `skin_dermatitis`.

To see it on screen: restart the backend (or push, Render restarts), then
"Generate again" for P1, P2 and P5. Drafts made before keep the old code.
