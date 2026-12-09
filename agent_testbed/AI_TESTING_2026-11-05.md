# AI testing, 5 November 2026

Testing the agent on real patients from the Patient Intelligence API, by
condition: 10 with asthma, 10 with diabetes, 10 with hypertension. For each
patient we record what the app gave (from the tester) and what the patient's
record says (checked through the API's summary and timeline), and whether the
app got it right.

Patients come from the API (`CLINIC_SOURCE=api`). Plans are saved only in the
temp DB. Nothing reaches a patient until a doctor approves.

Patient IDs are shortened to the first 8 characters; full IDs are in the list
at the end.

## What we check for each patient

- Conditions found, and whether BP, diabetes or asthma is under control
- Severity, and the reasons if severe
- The draft: AI, rules, or "doctor must write"; the exercises picked
- Readings used (BP, sugar, Hb, SpO2, pulse) and any warnings
- Whether this matches the record

## Results

### Asthma

| Patient | App result | Record (API) | Correct? | Notes |
|---|---|---|---|---|
| 069d26fe | **Mild, AI draft** (tested 10 Nov): Walking 1×10 min, Belly Breathing 1×5 min, Seated Knee Straightening 2×8 each side, Shoulder Circles 2×5. Asthma under control (AI + rules). Readings used: BP 120/80, SpO2 98%, pulse 79 (2026-10-03). Warning shown: screening says "not suitable" (research, not a safety check). Missing: "recent asthma control readings or any exacerbations" | 57 M, BMI 21, 7 visits (2026-07-31 → 10-03), all for tinea (fungal skin infection of feet, buttocks, body), on fluconazole / itraconazole; long care note in Marathi (hygiene). Asthma recorded by a doctor and in the health history. No breathlessness, wheeze or emergency. SpO2 96–98%. BP 120/80 latest (123/96 on 09-21 flagged BP_DIA_HIGH, not the latest). API flags: missed follow-up 10-18 (high), weight −6% in 19 days, azole without liver tests, no glucose with recurrent fungal infection (medium) | Yes | Not severe is right: no refer condition, warning complaint or critical flag. Asthma controlled is right. Checked in the temp DB: all 4 exercises on the allowed list for `asthma_controlled`, all "safe", at the starting doses (age 57: no reduction); `violations()` finds none. Note 28 below |
| 0d23d4bb | Severe: "Doctor must write" (tested 10 Nov, after the note 29 fix). Reasons: asthma not under control (`asthma_uncontrolled`, AI + rules); chest pain and breathlessness in the complaint on 2026-09-21; AI rated it severe. Readings used: BP 120/75, SpO2 96%, pulse 96 (2026-09-21) | 65 M, BMI 22.2, 1 visit (2026-09-21, 50 days ago): "Cough, difficulty in breathing, chest pain", diagnosis "Br. Asthama with ac exacerbation"; **referred for hospitalization (SOS)**; note: asthma 5 years, hospitalized for it last year. Asthalin inhaler, nebulization, Deriphyllin, antibiotic. API flags: chest pain with cardiovascular risk, recurring respiratory symptoms (medium) | Yes | Every reason is in the record: the AI's quote "with ac exacerbation" lets it say not controlled, and the rules agree (breathlessness). All panels now show the same patient. The referral isn't one of our reasons (open question, `QUESTIONS_FOR_DOCTOR.md` 6.1); no effect here. The AI's "missing" lines ask about his medicines, which are in the record (noise, display only) |
| 11c3ad0b | Severe: "Doctor must write" (tested 10 Nov). Reason: BP not under control (`high_bp`, from the AI + flags). Asthma under control (AI + rules). Readings used for the plan: none in the last 90 days. Missing: recent BP readings | 38 F, BMI 21.2, 1 visit (2026-07-17, 116 days ago): complaint "K/C/O-Ashtma", diagnosis "Gen weakness", vitamins and omeprazole. Asthma recorded by a doctor and in the health history. **No hypertension diagnosis**; BP 128/94 with BP_DIA_HIGH (ABNORMAL). SpO2 99, no breathlessness or wheeze. Temperature 35.4 flagged LOW (API: °C typed as °F) | Yes (safe), but inconsistent | Severe follows our rule: the latest BP is flagged HIGH. Asthma controlled is right. Temperature LOW correctly ignored. The "missing recent BP" line is right this time (reading over 90 days old). Tested before on 3 Nov: severe (high BP, asthma). Notes 16–17 below |
| 15f36e5b | Severe: "Doctor must write" (tested 10 Nov). Reasons: asthma not under control (`asthma_uncontrolled`, AI + rules: SpO2 93% on 2026-08-21); AI rated it severe. Readings used: BP 106/66, SpO2 93%, pulse 99 (2026-08-21) | 58 F, 1 visit (2026-08-21, 81 days ago): "Fever, cough, body pain", no diagnosis; note "cough, cold, acidity and fever, recurrent UTI". Asthma recorded by a doctor. SpO2 93 (SPO2_LOW, ABNORMAL), temperature 99.7 °F. Weight 100.4 kg, **no height**, so no BMI. Antibiotic, paracetamol. Screening: not suitable (acute fever / infection) | Yes | Our asthma rule: a latest SpO2 below 94% means not controlled, so a doctor decides. The low SpO2 came with a fever and cough, so it may be the infection, but sending her to a doctor is right either way. No BMI because height is missing (data gap, accepted), so "Overweight" can't be checked at 100 kg. The side panel said "No height/weight recorded" though the weight is there (also note 21). **Fixed, 2026-11-10:** `frontend/src/App.jsx` now shows e.g. "Weight 100.4 kg (2026-08-21) · no BMI: height not recorded", or "height 98 cm looks wrong" (035a8857) |
| 1c9068f5 | Severe: "Doctor must write" (tested 10 Nov). Reason: chest pain in the complaint on 2026-07-25. Asthma under control (AI + rules). Readings used: none in the last 90 days. Missing: details of the chest and leg pain; recent BP and asthma readings | 60 M, 1 visit (2026-07-25, 108 days ago): "Chest pain, and leg pain", **no doctor, diagnosis or prescription** (likely a vitals-only visit). Asthma recorded by a doctor. BP 117/84, SpO2 99%, pulse 86, no flags. Weight 51 kg, no height. API flag: chest pain with cardiovascular risk (medium) | Yes | Chest pain within 6 months sends him to a doctor. Asthma controlled is right (no breathlessness, SpO2 99%; the SpO2 is 108 days old, the window question of note 17). The new weight line shows ("Weight 51 kg · no BMI: height not recorded"). **To open him:** the Doctor tab said "No doctors found … (unknown id, or under 18)" because no visit has a doctor; tested by picking any doctor first, then pasting the id. The message's reason is wrong (display only) |
| 234c4df2 | Severe: "Doctor must write" (tested 10 Nov). Reason: chest pain in the complaint on 2026-07-14 ("Upper back and chest pain"). Asthma under control (AI + rules); long-standing back pain (rules, from "LBP"). Concern: referred for a surgeon's opinion. Readings used: none in the last 90 days | 40 F, 1 visit (2026-07-14, 119 days ago): "Upper back and chest pain", diagnosis "LBP with ? bleeding hemorrhoids", **referred for a surgeon's opinion**; note "BP 116/68, **Hb 8.3 g%**; backache, right shoulder pain, constipation, bleeding per rectum, ECG normal". Asthma recorded by a doctor. SpO2 99%, no flags. Weight 48 kg, no height. Iron, calcium, laxatives | Yes | Chest pain within 6 months sends her to a doctor. Asthma controlled is right. "LBP" is matched by the aliases. The Hb of 8.3 is only in the doctor's note, so our Hb rule (below 10: nothing vigorous) can't see it: a data gap, accepted; the doctor sees the note. The AI's "missing asthma medicines" is true here (none in the record) |
| 25ce6ed8 | Severe: "Doctor must write" (tested 10 Nov). Reasons: asthma not under control (`asthma_uncontrolled`, AI + rules: breathlessness on 09-25 and 09-30); not listed (`other_unlisted`, rules) from "Post viral polyarthralgia?"; breathlessness in two complaints. Also knee pain (complaint only). Readings used: BP 100/65, SpO2 97%, pulse 87 (2026-09-30) | 59 M, BMI 19.5, smoker, 3 visits (2026-09-25 and 09-30, 41–46 days ago): "Cough, cold, fever, breathing difficulty" (Br. asthma with acute exacerbation); follow-up "weakness, breathing problem" (known case of asthma), note "feeling better"; "Join pain, knee pain" (post-viral polyarthralgia?, hot fomentation). Asthma 9 years. SpO2 97–98%. Temperature flags LOW only. Asthalin, Deriphyllin, antibiotic, diclofenac | Yes | Breathlessness within 6 months makes asthma not controlled, and the 09-25 diagnosis says "acute exacerbation". "Polyarthralgia" matched the alias (joints not named). Temperature LOW ignored. The "Join pain" typo isn't matched, but polyarthralgia covers it. Smoking is shown to the doctor; no rule uses it |
| 26fde3bc | Severe: "Doctor must write" (tested 10 Nov). Reasons: nerve-related problem (`neurological`, AI + rules) from "Diabetic Neuropathy"; not listed (`other_unlisted`, rules) from "all joint pain"; numbness or tingling on 08-06 and 08-21. Asthma, BP and sugar all under control. Readings used: BP 128/60, sugar 78–130, SpO2 97%, pulse 70 (2026-09-24) | 78 M, BMI 23.6, 7 visits (2026-08-06 → 09-24): T2DM, HTN, bronchial asthma (10 years); diabetic neuropathy; DJD with physio advice in the note; complaints include tingling and numbness in hands and feet, all joint pain, and on 08-06 "**shortness of breathing**". Fasting sugar 78, random 130 (not flagged). BP 128/60 (ELEVATED only); diastolic 56 LOW on 08-28. Metformin, glimepiride, inhalers, theophylline, gabapentin. API flags: breathlessness with cardiovascular risk, possible neuropathic symptoms, missed follow-up (medium) | Yes (safe), but a warning-list gap | Severe is right: diabetic neuropathy and tingling each need a doctor. Sugar controlled is right this time (a real reading, not flagged). **But "shortness of breathing" (08-06, 96 days ago) wasn't caught:** the list has "shortness of breath", and whole-word matching misses "breathing". It should have made asthma "not under control" and added a breathlessness reason. No effect here (severe anyway). Note 30 below |
| 2913ad8e | **Moderate, AI draft** (tested 10 Nov): Walking 1×10 min, Belly Breathing 1×5 min, Slow Breathing 1×5 min, Shoulder Circles 2×5. Asthma under control (AI + rules). Readings used: BP 109/75, SpO2 97%, **pulse 105** (2026-09-30). Pulse rule: "vigorous exercise left out: Running". Concern: elevated pulse | 58 F, BMI 29.6, 1 visit (2026-09-30, 41 days ago): complaint "Cough and vomiting", no diagnosis; **doctor's note: "Chest pain and vomiting and nausea. K/c/o RA on treatment."** Asthma recorded by a doctor and in the health history. Pulse 105 (ELEVATED), SpO2 97%. Only medicine: Emset (anti-vomiting). API flags: missed follow-up (high), recurring respiratory symptoms (medium) | Yes by our rules, but flagged | Checked in the temp DB: running left out for the pulse, all 4 exercises allowed at starting doses, no violations. **But the doctor's note says "chest pain" and "RA" (rheumatoid arthritis), and both would send her to a doctor if they were in the complaint or diagnosis.** The rules don't read notes (on purpose); the AI does read them but rated her moderate and didn't mention either. Note 31 below |
| 30ca6dbf | **Moderate, AI draft** (tested 10 Nov): Walking 1×5 min, Belly Breathing 1×3 min, Slow Breathing 1×3 min, Pursed-lip Breathing 1×3 min. Asthma under control (AI + rules). Readings used: BP 106/65, SpO2 99%, pulse 84 (2026-09-26). Age rules shown: running and 4 floor exercises left out, doses one step lower. Screening "not suitable" note shown | 66 M, BMI 28.1, 1 visit (2026-09-26, 45 days ago): "Astama patient cough stikness cold throat pain", diagnosis "Asthma"; note "Asthma cold cough". Asthma recorded by a doctor and in the health history. SpO2 99%, no flags. Antibiotic, cough and cold medicines | Yes | No breathlessness, wheeze or emergency, so asthma is controlled. Checked in the temp DB: each dose is the age-60+ dose (one step lower), floor and high-impact exercises left out, no violations. 3 of 4 picks are breathing exercises (variety: left as is, note 28) |

### Diabetes

| Patient | App result | Record (API) | Correct? | Notes |
|---|---|---|---|---|
| 00d6acb5 | Severe: "Doctor must write" (tested 10 Nov). Reason: not listed (`other_unlisted`, rules) from "Hyperthyroidism" / "thyroid". Diabetes, control not known (no sugar reading). Readings used: BP 121/73, SpO2 98%, pulse 89 (2026-09-24); no sugar or Hb. Missing: recent BP readings | 59 F, BMI 21.9, 1 visit (2026-09-24): "Cough and acidity problem", diagnosis "POST VIRAL BRONCHITIS, GERD DM". Diabetes and hyperthyroidism recorded by a doctor and in the health history. BP 121/73 (flag ELEVATED only, which doesn't count; no BP condition). No sugar reading. Steroid (Defcort), cough and acid medicines. API flags: steroid with diabetes, no glucose recorded (medium). Screening: not suitable (acute infection, rest until recovered) | Yes | Thyroid has no condition of ours, so a doctor decides: right by our rules. Diabetes label right. Note 20 below |
| 011f5bcd | Severe: "Doctor must write" (tested 10 Nov). Reason: not listed (`other_unlisted`, rules) from "Plantar fasciitis". BP, control not known (no BP reading); diabetes, control not known (no sugar reading). Readings used: none in the last 90 days. Missing: recent BP reading | 62 M, BMI 21.5, 1 visit (2026-08-08, 94 days ago): "Right Leg pain", diagnosis "Plantar fasciitis". Diabetes and hypertension recorded by a doctor and in the health history. **No BP or sugar reading ever**; pulse 80, SpO2 98. Ibuprofen, tramadol, calcium, B-complex; API flag "Oral NSAID with Hypertension and Type 2 diabetes" (medium). Note in Hindi: warm salt-water fomentation, standing-on-toes exercise, soft footwear | Yes | Heel pain has no condition of ours, so a doctor decides: right by our rules. Both "control not known" labels are right (no readings). Same result as on 3 Nov. Also in the hypertension list. Note 18 below |
| 035a8857 | Severe: "Doctor must write" (tested 10 Nov). Reasons: fresh injury (`acute_injury`, rules) from "Blunt injury to gluteal region"; BP not under control (`high_bp`, rules: latest BP flagged BP_SYS_HIGH). Diabetes, control not known (no sugar reading). Readings used: none in the last 90 days. Missing: recent blood sugar readings | 62 M, 1 visit (2026-07-28, 105 days ago): "Buttocks pain, injury", diagnosis "Blunt injury to gluteal region", ibuprofen; note (Hindi) "sit on a soft surface". Diabetes and hypertension recorded by a doctor and in the health history. BP 166/82 (BP_SYS_HIGH, ABNORMAL). Weight 75 kg, **height 98 cm** (a typing error), so no BMI. No sugar reading. API flags: BP above 130/80 target, NSAID with BP and diabetes (medium). Screening: not suitable (acute injury) | Yes | Both reasons come from the rules and both are backed by the record. Height 98 cm rightly ignored (we only accept 100–230 cm). The "missing" line now asks only for sugar, which is true (prompt fix of note 20 holding). Also in the hypertension list. Note 21 below |
| 03cf014c | Moderate, AI draft (tested 6 Nov): Walking 1×10 min, Slow Breathing 1×5 min, Seated Knee Straightening 2×8 each side, Wall Calf Stretch 2×10 s each side. Conditions: diabetes control not known, Overweight (rules, BMI 31.2). Readings: BP 131/90, SpO2 97, pulse 79 (2026-10-06); no sugar or Hb. Follow-ups: 1 missed (last 2026-10-16) | 33 F, BMI 31.2, 1 visit (2026-10-06): "skin Pigmertation", diagnosis Melasma, skin creams. Diabetes recorded by a doctor (not in the health history). **No hypertension diagnosis**, but BP 131/90 with BP_DIA_HIGH (ABNORMAL). No sugar reading. Follow-up on 2026-10-16 missed. Screening: not suitable (skin) | Yes | Not severe is right: no refer condition, warning complaint or critical flag. Re-ran the rules offline: the BP 131/90 rule (diastolic 90) left out Neck Hold, Wall Sit and Running; BMI 31.2 left out the 4 floor exercises; all 4 picks are "safe" and on the allowed list, at the grid's starting doses; no rule breaks. The patient instructions follow the prompt. The AI again listed "recent BP readings" as missing (one 31 days old) |
| 0abd37c0 | Severe: "Doctor must write" (tested 6 Nov). Reasons: critical temperature (TEMP_C_CRITICAL 34.9 on 08-19, 34.4 on 08-12); numbness or tingling in the complaint on 2026-08-19. Knee pain, back pain (complaint only), BP under control, diabetes control not known, Overweight (AI). Readings: BP 111/65 (08-12), SpO2 98, pulse 70 (08-19) | 65 F, BMI 28.8, 3 visits. 2026-08-12 (two visits): "Leg pain, knee pain, waist to leg pain", "Bilateral knee oa"; and cough, cold, constipation. 2026-08-19: "Left knee pain, waist pain, **tingling sensation in leg and hand**", "DJD knee spine"; note: physio, spine ROM and core strengthening. Diabetes and hypertension recorded. BP 111/65, no BP flag. Temperatures 94 / 94.8 °F (flagged critical). No sugar. API flag "Possible neuropathic symptoms". Follow-up 08-19 completed | Yes | One of the 4 temperature-error patients (`DATA_CHECK_2026-11-06.md`), but the result doesn't depend on it: tingling in a 65-year-old diabetic sends her to a doctor anyway. Notes 14–15 below |
| 0aee0bf6 | Severe: "Doctor must write" (tested 6 Nov). Reason: heart problem. BP under control, diabetes control not known. Readings used: BP 113/80, SpO2 97, pulse 92 (2026-10-07); no sugar or Hb. Follow-ups: 1 missed (last 2026-10-17) | 60 F, 39 kg, BMI 20.2, 1 visit (2026-10-07): "Leg itching", diagnosis "Boils", antibiotics. **Heart Failure**, diabetes and hypertension recorded by a doctor and in the health history. BP 113/80, no BP flag. No sugar reading. Follow-up on 2026-10-17 missed. Screening: not suitable (skin) | Yes | Heart failure always needs a doctor. BP and diabetes read right. Follow-up count right (fix from note 9). Note 13 below |
| 0b84894f | Severe: "Doctor must write" (tested 6 Nov). Reasons: heart problem, BP not under control, not listed (thyroid), AI rated it severe. Diabetes control not known. Readings used: BP 140/70, SpO2 99, pulse 78 (2026-09-16); no sugar or Hb | 63 F, BMI 20.8, 2 visits. 2026-09-09: "HT with DM with **IHD** with hypothyroidism"; note: "ECG lat wall ischaemia, BP 150/90 … backache, chest pain"; **referred to a cardiologist**. 2026-09-16: "HT with DM with hypothyroidism"; note: "tingling numbness RT upper limb and pain in neck". Both complaints only "Report study". BP 150/90 then 140/70 (BP_SYS_HIGH both times, ABNORMAL). Heart medicines (Sorbitrate, Clopid, Aten), Metformin, Eltroxin. No sugar reading. Follow-up on 2026-10-01 **missed** | Yes | Severe is clearly right: ischaemic heart disease with chest pain and a cardiology referral. Every reason is backed by the record. Notes 9–12 below |
| 0c2a35b2 | Severe: "Doctor must write". Reason: numbness or tingling in the complaint on 2026-08-06 ("Both leg pain, tingling sensation"). Knee pain (OA knee), BP under control, diabetes control not known. AI rated it moderate | 65 F, BMI 22.8, 3 visits. 2026-08-06: two visits the same day (eczema with one doctor; "both leg pain, tingling", OA knee with an orthopaedic doctor, who wrote a physio plan). 2026-09-23: eczema. Diabetes and hypertension recorded by a doctor. BP 116/68 (latest), 128/82 (flag ELEVATED only). No sugar reading. Prednisolone, ibuprofen, tramadol. API flags "Possible neuropathic symptoms" | Yes | Tingling in the legs of a diabetic may be neuropathy (the API flags it too), so sending her to a doctor is right. Tingling has no age rule; only dizziness changed. Notes 6–8 below |
| 0ee85327 | Severe: "Doctor must write". Reason: dizziness in the complaint on 2026-09-15. BP under control, diabetes control not known. AI rated it moderate | 80 M, 1 visit (2026-09-15): "burning in private part, dizziness, weakness", diagnosis UTI, antibiotics for 5 days, **referred to a higher centre**. Diabetes and hypertension recorded by a doctor and in the health history. BP 131/71 (flag ELEVATED, which doesn't count), SpO2 99, pulse 84, BMI 26.4. No sugar reading. Screening: suitable (because of "dizz": "Neurological benefits from exercise") | Yes | Severe because of dizziness, as our rules say (51 days ago, within 6 months). Reasonable for an 80-year-old with an infection and a referral. The rules made it severe even though the AI said moderate. Notes 3–5 below |
| 1123000d | Mild, "Sugar under control". AI draft: Walking 1×10 min, Slow Breathing 1×5 min, Seated Knee Straightening 2×8 each side, Shoulder Circles 2×5. Warning shown: screening says "not suitable" | 48 F, 1 visit (2026-09-09, skin: ACD, telogen). Diabetes recorded by a doctor and in the health history. BP 113/76, pulse 92, SpO2 99. **No sugar reading ever.** No height, so no BMI. Prednisolone 10 mg for 10 days; API flag "Oral steroid with Type 2 diabetes" (medium) | Yes, after fixes (retest 2) | The app read the record correctly. All 4 exercises are "safe" for controlled diabetes, at the grid's starting doses. But "under control" isn't supported by any reading (problem 1), and the "not suitable" warning means "no specific benefit", not "unsafe" (problem 2) |

### Hypertension

| Patient | App result | Record (API) | Correct? | Notes |
|---|---|---|---|---|
| 00e674b6 | Severe: "Doctor must write" (tested 10 Nov). Reasons: BP not under control (`high_bp`, rules: BP_SYS_HIGH, BP_DIA_HIGH); nerve-related problem (`neurological`) from "myelopathy"; chest pain in the complaint on 2026-10-03 ("chest heaviness"). Also cholesterol problem (health history). Readings used: BP 162/90, SpO2 99%, pulse 73 (2026-10-03). Missing: "recent blood pressure readings to assess control status over time" | 57 M, BMI 25.5, 1 visit (2026-10-03): "HTN, tightness in upper back, chest heaviness, swelling on back", diagnosis "myelopathy htn ibs"; note "back pain chest pain, neck pain, difficulty in defecation". Hypertension recorded by a doctor; high cholesterol in the health history. BP 162/90 (both flagged HIGH, ABNORMAL). API flags: chest heaviness with cardiovascular risk, BP above 140/90, NSAID with hypertension (medium) | Yes | Three reasons, each backed by the record; any one alone needs a doctor. The API flags agree. Note 22 below |
| 011f5bcd | | | | See diabetes |
| 01d3b1b1 | Severe: "Doctor must write" (tested 10 Nov). Reasons: BP not under control (`high_bp`, rules: BP_SYS_HIGH, BP_DIA_HIGH); dizziness in the complaint on 2026-09-23; AI rated it severe. Also Tension (`anxiety`, from a complaint only). Readings used: BP 175/94, SpO2 97%, pulse 70 (2026-09-23). No "missing" line | 75 F, BMI 18.3 (underweight), 1 visit (2026-09-23, 48 days ago): "Dizziness, headache, anxiety, nausea", diagnosis "HT"; note "BP 175/94; known case of HT, details of treatment not known". Hypertension recorded by a doctor and in the health history (20 years). BP 175/94 (both flagged HIGH). Temperature 35 flagged LOW only. Atenolol, Vertin, Rantac. API flags: symptoms with raised BP, BP above 140/90, underweight (medium) | Yes | Each reason is backed by the record. Dizziness stops the draft because she is 75 with BP (the 5 Nov rule). Temperature LOW correctly ignored. Note 23 below |
| 021e5f6a | Severe: "Doctor must write" (tested 10 Nov). Reasons: critical vital TEMP_C_CRITICAL 34.4 (2026-07-22); chest pain in two complaints on 2026-07-22. Conditions: knee pain and neck or back stiffness (both from "DJD spine and knee"), long-standing back pain (complaint only), BP under control, Overweight (rules, BMI 36.3). Readings used: none in the last 90 days. Missing: recent BP readings | 43 F, BMI 36.3, 4 visits (2026-07-22 and 07-27, two each, 106–111 days ago): "Knee pain, leg pain, acidity, backache, chest pain" (DJD spine and knee; note: physio, spine ROM, core strengthening); "Acidity, constipation, chest pain, headache"; then fungal infection, and cold, cough, fever. Hypertension recorded by a doctor and in the health history. BP 114/77, then 122/85 (ELEVATED only). Temperatures 94 and 92 °F (data errors). Amlodipine, Telma, ibuprofen, tramadol, antifungals. API flags: chest pain with cardiovascular risk, obese, 1 missed follow-up (high) | Yes | One of the 3 temperature-error patients, but **still severe without it**: chest pain in a complaint (106 days ago, within 6 months). "DJD spine and knee" now finds both the knee and the spine (the 6 Nov alias fix works). The "missing BP" line is right this time: the latest BP is 106 days old, so the filter kept it. Note 24 below |
| 02627342 | Severe: "Doctor must write" (tested 10 Nov). Reasons: BP not under control (`high_bp`, AI + rules: latest BP flagged BP_SYS_HIGH); critical vital TEMP_C_CRITICAL 34.4 (2026-08-03). AI rated it moderate. Readings used: none in the last 90 days. Missing: recent BP readings (checked in the temp DB: conditions and concern as expected) | 68 F, **BMI 17.2 (underweight)**, 1 visit (2026-08-03, 99 days ago): "Headache, heaviness, cold, cough, body pain", no diagnosis; note "productive cough, cold, headache; continue the old medicine". Hypertension recorded by a doctor and in the health history. BP 146/83 (BP_SYS_HIGH, ABNORMAL). Temperature 94 °F (data error). Antibiotic, cold and acid medicines. API flags: BP above 140/90, underweight, temperature below 95 °F (medium) | Yes | One of the 3 temperature-error patients, but **still severe without it**: BP 146 flagged HIGH. The "missing BP" line is right (latest BP 99 days old). Second underweight patient (see 01d3b1b1, note 23): added to `QUESTIONS_FOR_DOCTOR.md` |
| 035a8857 | See diabetes | | Yes | See diabetes |
| 03690848 | Severe: "Doctor must write" (tested 10 Nov). Reasons: not listed (`other_unlisted`, rules, complaint only) from "multiple joint pain"; critical vital TEMP_C_CRITICAL 34.6 (2026-07-28); dizziness ("giddiness in night", 2026-08-03); numbness or tingling (2026-08-03 and 07-28). Conditions: knee pain (OA knee), BP under control, long-standing back pain ("Low back ache"), neck or back stiffness (complaint only). Readings used: none in the last 90 days. Missing: recent BP readings; "details on any medications for knee pain" | 65 M, BMI 24.2, 4 visits (2026-07-28 and 08-03, two each, 99–105 days ago): knee pain, tingling in hands and legs, multiple joint pain (OA knee; note: physio, VMO and quadriceps strengthening, ankle pump, hamstring and calf stretching); headache, neck pain, giddiness at night (Htn); low back ache. Hypertension recorded by a doctor and in the health history (amlodipine 5 mg). BP 112/66, then 128/76 (ELEVATED only). Temperature 34.6 typed in the °F field. Diclofenac, Nucoxia, ibuprofen, gabapentin, methylcobalamin. API flags: two NSAIDs the same day (high), possible neuropathic symptoms, pain not settling (medium) | Yes | The last of the 3 temperature-error patients, and **still severe without it**: four other reasons, each in the record. Dizziness stops the draft at 65 with BP (5 Nov rule). BP controlled is right. "Low back ache" and "giddiness" are matched by the aliases. The "missing BP" line is right (latest BP 99 days old). Note 25 below |
| 03b43fae | Severe: "Doctor must write" (tested 10 Nov). Reason: dizziness in the complaint on 2026-09-16. BP under control (AI + rules). Readings used: BP 110/87, SpO2 97%, pulse 69 (2026-09-16). No "missing" line | 53 M, BMI 21.9, 1 visit (2026-09-16, 55 days ago): "Dizziness, headache", diagnosis "Dizziness"; note "**Hypotension** dizziness". Hypertension recorded by a doctor (not in the health history). BP 110/87 (diastolic ELEVATED only). No BP medicine on the prescription (vitamins, calcium, omeprazole). No API flags | Yes | Dizziness stops the draft because he has BP (5 Nov rule), though he is under 60. BP controlled is right by the flags. Note 26 below |
| 0428b1a2 | Severe: "Doctor must write" (tested 10 Nov). Reasons: COPD (`copd`, AI + rules) from "COPD/ ACS"; chest pain in the complaint on 2026-09-28. BP under control (AI + rules); Overweight (AI only, BMI 27.1). Readings used: BP 132/76, SpO2 99%, pulse 81 (2026-09-28). No "missing" line | 65 M, BMI 27.1, 1 visit (2026-09-28, 43 days ago): "Multiple Joints pain, cold, cough, chest pain, k/c/o htn", diagnosis "**COPD/ ACS**"; note "multiple joint pain, cough with sputum, fever; smoker". Hypertension recorded by a doctor. BP 132/76 (ELEVATED only). Temperature 36 flagged LOW only. Antibiotic, cough and acid medicines. API flags: chest pain with cardiovascular risk ("Hypertension, **Coronary artery disease** and age 65"), recurring respiratory symptoms (medium) | Yes (safe), but two alias gaps | Severe is right: COPD and chest pain each need a doctor. But **"ACS" (acute coronary syndrome, a heart condition) was not found** by the rules or the AI, and **"Multiple Joints pain" was not matched** (plural). Both would only add reasons. Note 27 below |
| 0575f4e7 | Severe: "Doctor must write" (tested 10 Nov). Reason: breathlessness in the complaint on 2026-09-15 ("breathing problem while walking"). BP under control (AI + rules). Readings used: BP 118/75, SpO2 96%, pulse 85 (2026-09-21); no sugar or Hb. Missing: recent BP readings | 65 F, BMI 25.8, 2 visits. 2026-09-15: "Frequent urination, report study, breathing problem while walking", UTI; note: "Rbsl 118 mg%, BP 123/80 … Old case of HT, **DM not taking any treatment** 2 months". 2026-09-21: follow-up, Myalgia, leg pain; note "Investigation normal, BP 118/75". Hypertension recorded by a doctor and in the health history (2 years). No vital flags. API flag "Chest pain / breathlessness with cardiovascular risk" (medium) | Yes | Breathlessness on exertion at 65 with hypertension needs a doctor; the API flags it too. BP controlled is right (118/75, not flagged). Visits now in the right order. Tested before: AI plan on 3 Nov (wrong), "doctor must write" for breathlessness on 4 Nov (right). Note 19 below |

## Problems found

### 1. Diabetes with no sugar reading is called "Sugar under control" (1123000d)
- **Seen:** the patient has no sugar reading at all, but the condition shows as
  "Sugar under control" and the AI wrote "currently managed and under control".
  The evidence line does say "no sugar reading in the recent visits", but the
  label and the AI's summary say the opposite. The API also flags a steroid
  (prednisolone), which can raise blood sugar.
- **Why:** `agent/routing.py` → `_uncontrolled()` returns "controlled" when
  there is no reading. BP has a cautious default when there's no reading
  (treated as 140–159/90–99); sugar has none.
- **To decide:** whether a diabetic patient with no sugar reading should show
  as "control unknown" (label only), or get a cautious default like BP.
  Either option makes the rules stricter. No medicine rules: the steroid flag
  stays information for the doctor.
- **Status: fixed (label only), 2026-11-05.** With no reading, the condition
  now shows as "Diabetes, control not known (no sugar reading)" (BP: "BP,
  control not known (no BP reading)"). The safety decision is unchanged.
  `agent/routing.py`; tests in `tests/test_safety.py`. Checked on 1123000d
  through the API.
- **Still open:** whether to also leave out vigorous exercise when there's no
  sugar reading, as BP's default does (a stricter rule). The AI's own
  one-line summary may still say "under control": it's written before the
  rules decide.
- **Retest 1 (07:11):** the condition name and evidence were right, but both
  AI-written lines still said "under control" ("The patient has diabetes,
  which is currently managed and under control"; draft: "suitable for a
  patient with controlled diabetes"). The draft had 3 exercises (Walking,
  Slow Breathing, Shoulder Circles), all safe.
- **Prompt fix:** `agent/prompts.py` now tells the assessment AI not to say
  whether BP, sugar or asthma is under control, and tells the draft AI to use
  the condition names it's given.
- **Retest 2 (07:26): correct.** Summary: "The patient has diabetes, which is
  currently managed" (no claim of control). Severity moderate. Condition
  "Diabetes, control not known (no sugar reading)". The AI now lists "recent
  blood sugar readings" as missing. Draft reason: "suits the patient with
  diabetes, control not known (no sugar reading)". 4 exercises, all safe:
  Walking, Slow Breathing, Seated Knee Straightening, Shoulder Circles.

### 2. The screening's "not suitable" warning is misleading (1123000d)
- **Seen:** the draft says "the exercise screening marks this patient not
  suitable for exercise". The API's reason is "Skin / Hair: exercise neither
  helps nor harms it" and "No cluster where exercise gives a specific benefit
  (not harmful either)". So "not suitable" here means "no specific benefit",
  not "unsafe".
- **Background:** the colleague's screening is general research on who
  benefits from exercise, not a safety check. "Not suitable" isn't a medical
  reason to stop exercise.
- **Status: fixed, 2026-11-05.** The draft's note now reads "the exercise
  screening (research, not a safety check) marks this patient not suitable
  … Its reason: …". The side panel shows the reason too, and its badge is
  amber, not red. `agent/draft.py`, `app/clinic_api.py`, `frontend/src/App.jsx`;
  test in `tests/test_clinic_api.py`.

### Smaller notes
- 1123000d: the AI listed "recent blood pressure readings" as missing, but
  the patient has no BP condition and BP 113/76 is 57 days old (within 90
  days). Harmless noise.
- 1123000d: no diabetes advice for the patient in the plan (eat before
  exercise, check your feet). Already known: `POC_GAPS.md` section 4.
- 0ee85327 (note 3): the dizziness came with an acute UTI (fever,
  antibiotics), so it has probably passed. It still blocks an AI draft for
  6 months. Same as `KNOWN_ISSUES.md` #7 (whether dizziness alone should stop
  a draft). For this patient the result is still sensible.
  **Decided (option 2), 2026-11-05:** dizziness stops a draft only at age 60+
  or with BP, diabetes or a heart condition; otherwise it's a concern for the
  doctor. 0ee85327 (80, diabetes, BP) is still sent to the doctor: checked
  through the API. `agent/routing.py`; 8 new tests.
- 0ee85327 (note 4): the "referred to a higher centre" isn't one of the
  severe reasons; our rules ignore referrals (only emergency visits count).
  The doctor sees it in the visit history. To decide: should a recent
  referral to a higher centre also send the patient to a doctor?
- 0ee85327 (note 5): the colleague's screening says "suitable" for the same
  dizziness our rules stop on ("Neurological benefits from exercise"). This
  confirms it's research, not a safety check.
- 0ee85327: BP 131/71 is "under control" for us (below 140/90; the flag is
  only ELEVATED). The API flags it as above the 130/80 target for diabetes.
  Our BP bands start at 140/90, so no change for the plan.
- 0c2a35b2 (note 6): the orthopaedic doctor's note already prescribes
  physiotherapy: "VMO and quadriceps strengthening, ankle pump, hamstrings and
  calf stretching, static cycling without resistance 10 min morning and
  evening". Our rules don't read notes, so this doesn't reach the plan; the
  doctor writing the plan sees it in the doctor's notes. Many of these are in
  our library (Seated Knee Straightening, Calf Stretch, Chair Hamstring
  Stretch, Ankle Circles). Idea: show a doctor's exercise advice from the
  notes next to the plan editor.
- 0c2a35b2 (note 7): two visits on 2026-08-06 with the same readings, so the
  vitals and flags show twice in the side panel. That's how the clinic
  recorded them (two visit IDs), not our bug. The panel could show each
  reading once.
- Pattern (1123000d, 0c2a35b2): the AI lists "recent blood pressure
  readings" as missing when there is one within 90 days (here 116/68, 43 days
  old). Harmless, but it happens often. A prompt line could fix it.
- 0c2a35b2 (note 8): the AI writes the quote into its "where" field
  (`doctor recorded: "Hypertension"`), so one evidence line reads
  `doctor recorded: "Hypertension": "Hypertension"`. Cosmetic.
- 0b84894f (note 9): **the Care box says "Follow-ups: 0 pending · 0 missed",
  but the patient missed the follow-up on 2026-10-01** (in the timeline, and
  the API's own flag says "1 missed follow-up"). With `CLINIC_SOURCE=api` we
  have no follow-up data (`care.followups` is empty in
  `app/clinic_api.py`), and the screen (`frontend/src/App.jsx`) shows an
  empty value as 0. Display only: follow-ups don't change the plan.
  **Fixed, 2026-11-06:** follow-ups are now read from the timeline's
  "Follow-up Schedule" lines, across every visit (`app/clinic_api.py` →
  `followup_counts()`). The Care box shows "0 pending · 1 missed (last
  2026-10-01)" for this patient, and "Follow-ups: none recorded" when the
  timeline lists none. The doctor chat sees the same counts. Tests in
  `tests/test_clinic_api.py`. Checked on 0b84894f through the API.
- 0b84894f (note 10): the clinic recorded **"Hyperthyroidism"**, but both
  diagnoses say **hypothyroidism** and she takes Eltroxin (a hypothyroid
  medicine). A clinic data error; the AI's summary copied "hyperthyroidism".
  It doesn't change the result (either one is "not listed", so a doctor
  decides), and the doctor sees both.
- 0b84894f (note 11): the real symptoms are only in the doctors' notes
  (chest pain, backache, tingling and numbness in the right arm, neck pain);
  the complaint field says "Report study". Our rules don't read notes, so the
  tingling isn't a warning reason here. No effect for this patient (severe
  anyway; the AI caught the chest pain in its concerns), but for a patient
  with nothing else it could be missed. Same as "conditions only in notes"
  (`DATA_CHECK_2026-11-06.md`, section 4).
- 0b84894f (note 12): BP not under control rests on 140/70 flagged
  BP_SYS_HIGH (systolic exactly 140), as our rule says. Her note that day
  says "BP 140/90". The cardiology referral isn't a severe reason by itself
  (same open question as note 4). Neither matters here: the heart condition
  alone makes her severe. The AI again listed "recent BP readings" as
  missing, with one 51 days old.
- 0aee0bf6 (note 13): **an AI evidence line names the wrong source.** It
  says `visit 2026-10-07, diagnosis: "Diabetes Mellitus"`, but that visit's
  diagnosis is "Boils"; "Diabetes Mellitus" is in the doctor-recorded
  conditions. `agent/assess.py` → `_check()` only checks that the quote is
  somewhere in the record, not in the visit and field the AI names. The
  condition is right; the line could make a doctor think diabetes was
  diagnosed at that visit. No plan changes. Proposed fix (to decide): check
  the quote against the named field and date, and if it isn't there, show
  where it was really found or mark the line "(AI)". Not changed (left as
  is, 2026-11-06).
- 0abd37c0 (note 14): **the AI added "Overweight" (`obesity`) at BMI 28.8**;
  our rule adds it only at 30 or above (`agent/conditions.py`, `OBESE_BMI`).
  Only stricter, so safe. To decide: which BMI cut-off we want (Indian
  guidelines use lower cut-offs, around 25), then say it in the assessment
  prompt so the rules and the AI agree.
- 0abd37c0 (note 15): "DJD knee spine" matched only the knee: the alias
  `djd spine → spondylosis` needs the two words next to each other. Back pain
  still came from "waist pain" in the complaint. An alias gap like
  `KNOWN_ISSUES.md` #9. **Fixed, 2026-11-06:** 4 rows added to
  `data/condition_aliases.csv` (`djd knee spine`, `djd knee and spine` →
  spondylosis; `djd spine knee`, `djd spine and knee` → arthritis_knee), so
  each of these finds both the knee and the spine. Only adds conditions
  (stricter). Test in `tests/test_clinic_api.py`. Takes effect on the next
  backend restart. Also seen again: a doctor's physio advice in the note
  (note 6), and two same-day visits with the same readings (note 7).
- 11c3ad0b (note 16): **a high BP reading with no BP diagnosis gives
  different results depending on whether the AI notices it.** Here the AI
  quoted "128/94" as `high_bp`; `agent/assess.py` → `_check()` hands that to
  the flags, the latest BP is flagged BP_DIA_HIGH, so `high_bp` → severe.
  03cf014c is the same situation (no BP diagnosis, 131/90 flagged
  BP_DIA_HIGH), but the AI didn't add BP, so she got an AI draft with only
  the BP band limits. The rules alone never check BP control without a BP
  diagnosis. To decide: either the rules always check it when a BP flag is
  HIGH (stricter; 03cf014c would become severe), or a BP finding with no
  diagnosis is left to the reading bands, not `high_bp` (less strict, needs
  a go-ahead; for 11c3ad0b the reading is over 90 days old, so no BP limit
  would apply at all).
- 11c3ad0b (note 17): **the two BP checks use different time windows.**
  "Under control" (`agent/routing.py` → `_uncontrolled()`) takes the latest
  BP reading at any age (here 116 days), while the plan's reading bands use
  only the last 90 days. So the doctor sees "Readings used: none in the last
  90 days" next to "BP not under control" from a July reading. The asthma
  check's SpO2 (99%, same date) has no window either. Not wrong for this
  patient, but confusing. To decide: one window for both, or show the
  reading's age on the "not under control" line.
- 011f5bcd (note 18): **plantar fasciitis alone sends the patient to a
  doctor**, as `WORK_SUMMARY_2026-11-04.md` question 3 expected. The
  doctor's note (Hindi) already prescribes a standing-on-toes exercise,
  which is our Calf Raise, plus soft footwear and warm salt-water
  fomentation. A second case for researching heel pain next, and for showing
  a doctor's exercise advice from the notes next to the plan editor (note 6).
  Smaller: "Plantar fasciitis" shows twice (as `other_unlisted` and again as
  an AI concern), and one evidence line uses the field name
  `recorded_conditions:` (cosmetic, like note 8). The NSAID flag stays
  information for the doctor (no medicine rules).
- 0575f4e7 (note 19): **diabetes is still missed**: it's only in a doctor's
  note ("DM not taking any treatment"), and the one sugar reading (random
  118 mg%) is only in a note too. The rules don't read notes on purpose
  (`DATA_CHECK_2026-11-06.md`, section 4), and the AI, which does see the
  notes, didn't add it either. No effect here (severe anyway), but without
  the breathlessness she would get a draft with no diabetes in it. Also seen
  again: the AI lists "recent BP readings" as missing with one 50 days old,
  and the `recorded_conditions:` field name in an evidence line.
  **Accepted (2026-11-10):** missing data is a clinic-side gap. If a
  condition or reading isn't in the record's fields, we can't act on it; the
  doctor sees the notes on screen.
- 00d6acb5 (note 20): thyroid alone sends the patient to a doctor (like
  0b84894f). With heel pain (011f5bcd), these are the uncovered conditions
  seen most so far. "Hyperthyroidism" shows three times (as `other_unlisted`
  and as two AI concerns), the same repeat as note 18. The AI again lists
  "recent BP readings" as missing, with one 47 days old and no BP condition:
  the 5th time (prompt noise, not a data gap).
  **Why:** the assessment prompt's `missing` item gave "no recent BP
  reading" as its only example, and the AI, told not to judge BP control
  from readings, asked for readings "to assess control status".
  **Fixed, 2026-11-10:** item 6 of `ASSESS` in `agent/prompts.py` now says
  missing means "not in PATIENT_RECORD", a reading from the last 90 days
  counts as recent, and not to list readings to judge control. Retest on
  00d6acb5: the BP line is gone; it now lists "recent blood sugar readings",
  which is true (no sugar reading at all). Rules result unchanged.
- 035a8857 (note 21): the injury is 105 days old but still counts as
  "fresh", because diagnoses have no time limit (`KNOWN_ISSUES.md` #5, still
  to decide). No effect here: BP 166/82 alone makes him severe. Smaller: the
  side panel says "No height/weight recorded" though the weight (75 kg) is
  there; only the height is bad. One AI evidence line names the wrong
  source (`health history: "Diabetes Mellitus"`; it's in the
  doctor-recorded conditions), like note 13. Both cosmetic.
- 00e674b6 (note 22): **the "missing BP readings" line came back** after
  the note 20 prompt fix, now worded "to assess control status over time",
  with a reading 38 days old. So the fix works most of the time (00d6acb5,
  035a8857 were clean) but not always: the AI now asks for a trend instead.
  Display only. To decide: leave it, or drop such lines in code (in
  `agent/assess.py`, remove a "missing" line about BP or sugar readings
  when the plan already has a reading of that kind from the last 90 days).
  **Fixed, 2026-11-10:** `agent/assess.py` → `_drop_known_missing()` does
  exactly that (the AI's raw answer in `ai_output` is kept unfiltered). A
  true line stays (00d6acb5's sugar), and so does one when the only reading
  is older than 90 days. Retest on 00e674b6: no "missing" line; severity,
  reasons and readings unchanged. 209 tests pass.
- 01d3b1b1 (note 23): the AI's summary says "uncontrolled hypertension"
  although the prompt tells it not to judge control; harmless here, since
  the rules agree. One evidence line says `visit 2026-09-23, diagnosis:
  "Hypertension"` but that visit's diagnosis is "HT" ("Hypertension" is in
  the doctor-recorded conditions), like note 13; and the anxiety complaint is
  listed twice. Cosmetic. We have no rule for underweight (BMI 18.3 at 75):
  no effect here, a point for the clinician review.
- 021e5f6a (note 24): the chest pain came with acidity in both complaints,
  so it may well be stomach-related, but the rule is right to let a doctor
  decide. Also seen again: same-day duplicate visits (note 7), physio advice
  in a doctor's note (note 6), and an AI evidence line with the wrong source
  (`vital flags: "Hypertension"`, note 13). Cosmetic.
- 03690848 (note 25): the AI lists "details on any medications for knee
  pain" as missing, but the record has them (diclofenac, Nucoxia, ibuprofen,
  diclofenac gel). Same kind of noise as the BP line (note 20), but the
  filter only covers BP and sugar. Display only; left as is. "Multiple joint
  pain" going to a doctor is the "pain in many joints" gap in
  `QUESTIONS_FOR_DOCTOR.md`, not the "knee joint pain" bug (`KNOWN_ISSUES.md`
  #1): here several joints really are named. Physio advice in a doctor's
  note again (note 6). All 3 temperature-error patients (021e5f6a,
  02627342, 03690848) had other real reasons: the temperature changed no
  result.
- 03b43fae (note 26): the doctor's note says "**hypotension** dizziness"
  (low BP), while the patient's recorded condition is hypertension. Our
  rules only look for high BP: there is no rule for low BP, and the note
  isn't read. No effect here (dizziness already sends him to a doctor).
  Added to `QUESTIONS_FOR_DOCTOR.md` (should low BP have a limit?). Cosmetic
  again: `recorded_conditions:` in an evidence line.
- 0428b1a2 (note 27): **two alias gaps** in `data/condition_aliases.csv`.
  1. **"ACS"** isn't there: we have `cad`, `ihd`, `mi`, `angina` →
     `heart_condition`, but not `acs` or "acute coronary syndrome". The AI
     missed it too; the colleague's API read it as coronary artery disease.
  2. **"joints pain"** (plural) doesn't match `joint pain` (whole words), so
     03690848 ("joint pain") went to a doctor for it and this patient didn't.
  No effect here (COPD and chest pain already make him severe), but for a
  patient with nothing else, a heart condition could be missed. Proposed
  rows (only add conditions, so stricter; not added yet):
  `text,acs,heart_condition,acute coronary syndrome`,
  `text,acute coronary syndrome,heart_condition,`,
  `text,joints pain,other_unlisted,joint not named: doctor decides`.
  **Added, 2026-11-10** (after `mi` and `joint pain`). Checked offline: "COPD/
  ACS" now matches `acs`, "Multiple Joints pain" matches `joints pain`, and
  "acs" isn't matched inside other words. 209 tests pass. Takes effect on
  the next backend restart; retest 0428b1a2 then (expect heart problem and
  not listed added to the severe reasons).
  **Retest after restart (2026-11-10): correct.** Severe reasons now: COPD,
  **heart problem** (from "COPD/ ACS", rules + AI), **not listed** (from
  "Multiple Joints pain", rules), chest pain. BP under control unchanged.
  This run the AI didn't add Overweight (it varies between runs; the rule
  is 30).
  Smaller: the AI added Overweight at BMI 27.1 (our rule: 30), like note 14;
  its concern says BP is "currently elevated" next to "BP under control"
  (132/76 is ELEVATED only); field name `diagnosis_provisional` in an
  evidence line. Cosmetic.
- 069d26fe (note 28): **the drafts look alike.** All three AI drafts so far
  (1123000d, 03cf014c, 069d26fe) have Walking and Seated Knee Straightening,
  and two have Shoulder Circles, although 27 exercises were allowed here.
  Same as `KNOWN_ISSUES.md` #10. For the doctor: he has a fungal infection
  of the feet and Walking's note says "wear closed shoes" (they keep feet
  damp); the doctor decides. The "missing asthma control" line asks for
  something the rules already decided (our filter covers only BP and sugar);
  display only. The API's weight loss (−6% in 19 days) and missed follow-up
  aren't used by our rules; the doctor sees them.
  **Left as is (2026-11-10):** the picks are safe and the doctor edits the
  plan; variety isn't a concern for now.
- 0d23d4bb (note 29): **the Doctor tab showed the previous patient's
  plan.** After switching from 069d26fe to 0d23d4bb, the side panel ("What
  the agent sees") showed 0d23d4bb, but the assessment, the draft and the
  visit history still showed 069d26fe (fungal infection, BP 120/80 on
  10-03, 7 visits); a "Generate plan" at 10:47 was saved for 069d26fe. The
  backend was right (checked: 0d23d4bb had no assessment, 1 visit). Cause:
  `AgentPanel` and `VisitHistory` refetch when the patient changes but
  aren't reset per patient, so the old patient stays on screen while the new
  one loads and a slow, late reply for the old patient can overwrite it. A
  doctor could have approved a draft thinking it was for the wrong patient.
  **Fixed, 2026-11-10:** `frontend/src/App.jsx` gives `AgentPanel` and
  `ContextPanel` (which holds the visit history) a `key` per patient, like
  the chat already had. Builds fine. **Retest: correct**: every panel shows
  0d23d4bb, and the result is severe from his own record (row above).
- 26fde3bc (note 30): **warning-list gap: "shortness of breathing"**. In
  `data/warning_complaints.csv` we have "shortness of breath" and "short of
  breath", but phrases match as whole words, so "breathing" isn't
  "breath". Same kind of gap as "joints pain" (note 27). For a patient with
  nothing else, breathlessness would be missed, and asthma would show as
  controlled. Proposed rows (only stricter): `shortness of
  breathing,Breathlessness`, `short of breathing,Breathlessness`.
  **Added, 2026-11-10** (after `short of breath`). Checked offline: his
  08-06 complaint now matches. 209 tests pass. Takes effect on the next
  backend restart; retest 26fde3bc then (expect breathlessness on 08-06
  added, and asthma "not under control").
  **Retest after restart (2026-11-10): correct.** New severe reasons:
  asthma not under control ("breathlessness in the complaint on 2026-08-06")
  and breathlessness on 08-06. Neuropathy, joint pain, tingling, BP and
  sugar unchanged.
- 2913ad8e (note 31): **an AI draft for a patient whose doctor's note says
  "chest pain".** The complaint field says only "Cough and vomiting"; the
  note says "Chest pain and vomiting and nausea. K/c/o RA on treatment."
  Our rules don't read notes, because a note can also say "no chest pain"
  (`DATA_CHECK_2026-11-06.md`, section 4). The assessment AI does see the
  notes and its instructions call chest pain severe, but it rated her
  moderate and listed neither chest pain nor RA. The doctor sees the note
  before approving, and nothing reaches the patient without approval. This
  is the first test where something in a note would have changed the
  result (0b84894f's chest pain was in a note too, but she was severe
  anyway). Added to `QUESTIONS_FOR_DOCTOR.md`: should warning words in
  notes stop the AI draft?
- **Notes 16–17 left as is (2026-11-10):** our test data is small and old;
  the real clinic data will have recent readings, and the result is safe.

## Summary

Finished 10 November 2026. **All 28 patients tested; every result is
safe and backed by the record.**

| Result | Patients |
|---|---|
| "Doctor must write the plan" (severe) | 23 |
| AI draft (mild or moderate) | 5: 1123000d, 03cf014c, 069d26fe, 2913ad8e, 30ca6dbf |
| Wrong decision | 0 |

Every AI draft was checked against the rules: only allowed exercises, at
the rules' starting doses (one step lower at 60+), reading rules applied
(e.g. pulse 105: no running), no violations.

**Fixed during testing (5–10 Nov):**
- Diabetes or BP with no reading now says "control not known" (problem 1)
- The screening's "not suitable" is labelled research, not a safety check (problem 2)
- Follow-ups read from the timeline (note 9)
- Alias gaps: "DJD knee spine" (note 15); "ACS", "acute coronary syndrome", "joints pain" (note 27)
- Warning-list gap: "shortness of breathing" (note 30)
- The false "missing BP readings" line: prompt change and a code filter (notes 20, 22)
- The Doctor tab showed the previous patient's plan after switching (note 29)
- The side panel said "No height/weight recorded" when the weight was there (15f36e5b)

**Open, for the doctor** (`QUESTIONS_FOR_DOCTOR.md`): warning words written
only in notes (note 31, the one case where it changed the result); time
windows (notes 16–17, 21); BMI cut-offs and underweight; low BP; thyroid,
heel pain and many-joint pain going to a doctor; tingling; referrals;
wrong temperatures.

**Left as is (cosmetic or accepted):** missing data (no sugar reading,
conditions only in notes); drafts look alike (note 28); AI evidence lines
sometimes name the wrong field (notes 13, 23); and conditions listed twice.

**Fixed after testing (10 Nov):** a patient with no doctor on any visit
(1c9068f5) can now be opened by any doctor: pasting the id shows "No doctor
is recorded on patient #…'s visits: choose any doctor above to continue",
and choosing a doctor keeps the patient (before, it cleared the patient).
Testbed screen only (`frontend/src/App.jsx`); this is a POC with no login.

## Patient list (full IDs)

| Condition | Patient ID |
|---|---|
| Asthma | 069d26fe-5bd8-4020-8fbe-5d473d44ce83 |
| Asthma | 0d23d4bb-8e96-46cb-a847-5591a8df9e3d |
| Asthma | 11c3ad0b-e097-4fe5-92e0-1d3c5f534a3d |
| Asthma | 15f36e5b-97f7-48e2-b8f0-7f9416992995 |
| Asthma | 1c9068f5-6c8c-4414-b6f2-01e2430d9839 |
| Asthma | 234c4df2-bb12-4212-a042-bc2c860c069b |
| Asthma | 25ce6ed8-6a49-4c60-add6-b0ef2dd43c6f |
| Asthma | 26fde3bc-f28f-4924-8095-1102ff1f5519 |
| Asthma | 2913ad8e-3410-4015-8ed6-d57a2d5231c0 |
| Asthma | 30ca6dbf-b0cc-4ebd-acf4-32eca41a1f53 |
| Diabetes Mellitus | 00d6acb5-e338-49c8-a8cd-8983280a884e |
| Diabetes Mellitus | 011f5bcd-45e7-40de-afcd-6e4217b5e0ac |
| Diabetes Mellitus | 035a8857-bae1-45b2-a6b8-b956f0e58865 |
| Diabetes Mellitus | 03cf014c-6e1d-4ad9-8702-2227bb767ee6 |
| Diabetes Mellitus | 0abd37c0-70d0-4294-b20a-62af9b3258d6 |
| Diabetes Mellitus | 0aee0bf6-6deb-4a43-b177-b051a7158775 |
| Diabetes Mellitus | 0b84894f-30bb-4fb6-b280-d25183ac6ce0 |
| Diabetes Mellitus | 0c2a35b2-7b0f-4599-9ca5-66909bfe6285 |
| Diabetes Mellitus | 0ee85327-dded-4f8b-884e-c7b29efc158f |
| Diabetes Mellitus | 1123000d-f824-4e54-8d9e-2c6823f086c3 |
| Hypertension | 00e674b6-0e41-40ad-a231-932951ef6e3f |
| Hypertension | 011f5bcd-45e7-40de-afcd-6e4217b5e0ac |
| Hypertension | 01d3b1b1-47b4-4eae-a1a7-6ac8d22df9a5 |
| Hypertension | 021e5f6a-c381-42fd-9427-cd690857ea5a |
| Hypertension | 02627342-0344-4805-a84e-2bb85daccea1 |
| Hypertension | 035a8857-bae1-45b2-a6b8-b956f0e58865 |
| Hypertension | 03690848-8d41-45d2-b1c1-8ef8c648044e |
| Hypertension | 03b43fae-a95a-45c0-8f61-5eebb84c6f10 |
| Hypertension | 0428b1a2-6df8-41e5-b351-56f3586184eb |
| Hypertension | 0575f4e7-5e61-4b90-a5c6-337523d2d91d |
