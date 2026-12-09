# 13. No floor exercises with a fungal skin infection

Manager's ID: R4 · Size: small · Status: **built 2026-11-20** (option A)

## Problem

Nothing links a skin problem to lying on a mat.

## Seen in

- **P2:** tinea on the feet and buttocks; the draft has Glute Bridge
  (lying on the back on a mat). That puts infected skin on a shared or
  damp surface, and the sweat and friction slow healing.

## Change, options

- A. **`skin_fungal` (fix 01) × floor exercises = `avoid`** in
  `data/safety_grid.csv` (Glute Bridge, Dead Bug, Seated Hamstring
  Stretch, Side-Lying Thigh Stretch). Every floor exercise has a chair or
  standing alternative already in the plan's slots (e.g. Sit to Stand,
  Mini Squat). Simple; no need to know where the infection is.
- B. Read the site from the complaint ("buttocks", "back", "groin") and
  avoid floor exercises only then. Needs word matching on free text; less
  reliable.
- Recommended: A. The doctor can still add a floor exercise (warning only).

Dermatitis (fix 01) keeps floor exercises (`safe`): it isn't catching.

## Done when

P2's draft has no Glute Bridge; its leg slot picks a standing or chair
exercise.

## Built (2026-11-20, option A)

- `data/safety_grid.csv`: `skin_fungal` × Glute Bridge, Dead Bug, Seated
  Hamstring Stretch, Side-Lying Thigh Stretch (every exercise with position
  "floor") = `avoid`, note: "Lying or sitting on the floor puts infected
  skin on a mat that is often shared or damp, and the friction and sweat
  slow healing: a chair or standing exercise instead while the infection
  lasts." `skin_dermatitis` keeps them `safe`.
- The doctor can still add a floor exercise (a warning only).
- Tests in `tests/test_joint_hand_skin.py` (3 new: one also fails if a new
  floor exercise is added without its fungal row); 466 pass.
- Tested with Claude (in memory only): P2 now Walking, **Sit to Stand**,
  Wall Push-up, Standing on One Leg, Belly Breathing (was Glute Bridge).
  P5 (dermatitis) keeps Glute Bridge.
