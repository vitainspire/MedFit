# 08. Flag a height that changes between visits

Manager's ID: R6 · Size: small · Status: **built 2026-11-20**

## Problem

BMI uses the latest height only. A typing error in height changes the BMI,
and so which rules fire (BMI 30+ removes floor and high-impact exercises).

## Seen in

- **P1:** 158 cm now; 165 cm on 18 May and 1 Jun. Weight 78 kg: BMI 31.2
  with 158 cm, 28.7 with 165 cm. At 28.7 the BMI 30+ rules wouldn't fire.
  Nothing says so: the 165 cm visits are older than the 10 visits the AI
  reads.
- **P2:** heights 159–164 cm. The AI noticed this one (it was in its 10
  visits), so it depends on luck.

## Change

1. `agent/routing.py` (with the other concerns, like underweight): read
   every height in the recent vitals; if they differ by more than 2 cm,
   add a concern: "Height recorded as 158 cm (latest) and 165 cm
   (2026-06-01): BMI 31.2 or 28.7. Please check the height."
2. The rules keep using the latest height (no guess).
3. Test: P1-style vitals → the concern with both BMIs.

## Done when

P1's assessment shows both heights and both BMIs.

## Built (2026-11-20)

- `agent/routing.py` → `_height_concerns()`, added to the concerns in
  `finalize()`: every height in the recent vitals (100–220 cm), each with
  the newest date it was recorded. If they differ by more than 2 cm
  (`HEIGHT_DIFFERS_CM`): a concern with the heights (the one the BMI uses
  first), the BMI with each (two heights) or the range (more), and, if the
  BMIs fall on both sides of 30 or 18.5, that those rules depend on it.
  The rules keep using the latest height.
- Tests in `tests/test_low_bp_underweight.py` (3 new); 443 pass.
- Checked on the real records (read-only):
  - P1: "Height recorded differently between visits: 158 cm (latest,
    2026-10-10), 165 cm (2026-06-01). With 78 kg that is BMI 31.2 or 28.7.
    The BMI 30 rules depend on which is right (the latest height is used).
    Please check the height."
  - P2: "… 159 cm (latest, 2026-10-03), 160 cm, 164 cm, 162 cm … BMI 19.7
    to 21 (latest 21). Please check the height."
  - P3, P4, P5: no line (one height each).
