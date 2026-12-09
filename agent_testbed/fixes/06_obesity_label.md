# 06. BMI 30 or above is "Obesity", not "Overweight"

Manager's ID: A1 · Size: tiny · Status: **built 2026-11-20**

## Problem

The `obesity` code is added only at BMI 30 or above, but its name is
"Overweight". The colleague's flag for the same patient says "obese".

## Seen in

- **P1, P4** (BMI 31.2): "Overweight".

## Change

1. `data/conditions.csv`: `obesity` name → "Obesity (BMI 30 or above)".
2. Check tests and texts that say "Overweight" for this code.

## Done when

P1 and P4 read "Obesity".

## Built (2026-11-20)

- `data/conditions.csv`: `obesity` is named **"Obesity"**, not
  "Obesity (BMI 30 or above)" as first proposed: the code also comes from
  a doctor's "obesity" / "obese" in a diagnosis, which may be at a lower
  BMI (Asian Indian cut-off 25). The evidence line shows which: "BMI 31.2"
  or the doctor's words.
- Nothing else named the label (one test input updated); 1 new test, 433 pass.

## Related

The BMI cut-off (30 WHO or 25 Asian Indian) is still an open doctor
question (`QUESTIONS_FOR_DOCTOR.md` 1a).
