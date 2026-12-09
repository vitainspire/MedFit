# Missing vitals: test patients, 20 November 2026

33 test patients (`TESTING_CHECKLIST.md` and the 5 review patients), read from
the colleague's Patient Intelligence API, read-only. **Cross-checked** the same
day against the raw `/summary` and `/timeline` of every patient (see How it was checked).

## Result

- **Every patient has some vitals**: each has at least one visit with readings. What is missing is particular readings (below).
- **Hb is never recorded as a vital** for any patient: no `/summary` contains an Hb
  label. One patient (016e4c77) has Hb, from an uploaded lab report only.
- **Sugar is recorded as a vital for 2 patients only** (26fde3bc, bd8b445c); one more
  (016e4c77) has it from a lab report.
- **011f5bcd** (diabetes and hypertension) has **no BP reading at all**: its one visit
  (2026-08-08) records pulse, SpO₂, temperature, weight and height, no BP.

| Patient ID | Visits with vitals | Never recorded | Note |
|---|---|---|---|
| 011f5bcd-45e7-40de-afcd-6e4217b5e0ac | 1 | BP, Sugar, Hb |  |
| 1123000d-f824-4e54-8d9e-2c6823f086c3 | 1 | Sugar, Hb, Height |  |
| 15f36e5b-97f7-48e2-b8f0-7f9416992995 | 1 | Sugar, Hb, Height |  |
| 1c9068f5-6c8c-4414-b6f2-01e2430d9839 | 1 | Sugar, Hb, Height |  |
| 234c4df2-bb12-4212-a042-bc2c860c069b | 1 | Sugar, Hb, Height |  |
| 2913ad8e-3410-4015-8ed6-d57a2d5231c0 | 1 | Temperature, Sugar, Hb |  |
| 0017c9d8-6747-4036-ade6-915883b5b123 | 8 | Sugar, Hb |  |
| 00d6acb5-e338-49c8-a8cd-8983280a884e | 1 | Sugar, Hb |  |
| 00e674b6-0e41-40ad-a231-932951ef6e3f | 1 | Sugar, Hb |  |
| 01d3b1b1-47b4-4eae-a1a7-6ac8d22df9a5 | 1 | Sugar, Hb |  |
| 021e5f6a-c381-42fd-9427-cd690857ea5a | 4 | Sugar, Hb |  |
| 02627342-0344-4805-a84e-2bb85daccea1 | 1 | Sugar, Hb |  |
| 035a8857-bae1-45b2-a6b8-b956f0e58865 | 1 | Sugar, Hb |  |
| 03690848-8d41-45d2-b1c1-8ef8c648044e | 4 | Sugar, Hb |  |
| 03b43fae-a95a-45c0-8f61-5eebb84c6f10 | 1 | Sugar, Hb |  |
| 03cf014c-6e1d-4ad9-8702-2227bb767ee6 | 1 | Sugar, Hb |  |
| 0428b1a2-6df8-41e5-b351-56f3586184eb | 1 | Sugar, Hb |  |
| 0575f4e7-5e61-4b90-a5c6-337523d2d91d | 2 | Sugar, Hb |  |
| 069d26fe-5bd8-4020-8fbe-5d473d44ce83 | 7 | Sugar, Hb |  |
| 0abd37c0-70d0-4294-b20a-62af9b3258d6 | 3 | Sugar, Hb |  |
| 0aee0bf6-6deb-4a43-b177-b051a7158775 | 1 | Sugar, Hb |  |
| 0b84894f-30bb-4fb6-b280-d25183ac6ce0 | 2 | Sugar, Hb |  |
| 0c2a35b2-7b0f-4599-9ca5-66909bfe6285 | 3 | Sugar, Hb |  |
| 0d23d4bb-8e96-46cb-a847-5591a8df9e3d | 1 | Sugar, Hb |  |
| 0ee85327-dded-4f8b-884e-c7b29efc158f | 1 | Sugar, Hb |  |
| 11c3ad0b-e097-4fe5-92e0-1d3c5f534a3d | 1 | Sugar, Hb |  |
| 25ce6ed8-6a49-4c60-add6-b0ef2dd43c6f | 3 | Sugar, Hb |  |
| 30ca6dbf-b0cc-4ebd-acf4-32eca41a1f53 | 1 | Sugar, Hb |  |
| 6959e408-f855-4f21-82b7-87a346012529 | 20 | Sugar, Hb |  |
| bdbdc1f3-052a-4f33-add9-854e2cd190e7 | 23 | Sugar, Hb |  |
| 26fde3bc-f28f-4924-8095-1102ff1f5519 | 7 | Hb |  |
| bd8b445c-bc70-4c42-ba93-8af0b7da478b | 20 | Hb |  |
| 016e4c77-97b3-415f-a621-e15a8813d31d | 6 | nothing | Sugar and Hb only from an uploaded lab report (glucose 128.4 mg/dL, HbA1c 7.6%, Hb 12.3 g/dL), not in the visit vitals |

## Diabetes patients missing the sugar reading

13 of the 33 have diabetes on record. **10 have no sugar reading at all**, at any visit
or in any lab report. The other 3 have one reading only, and 2 of those are older than
90 days. So none of the 13 has a recent sugar reading in the visit vitals except 26fde3bc.

| Patient ID | Diabetes recorded in | Sugar reading |
|---|---|---|
| 00d6acb5-e338-49c8-a8cd-8983280a884e | recorded condition (Diabetes Mellitus); health questionnaire; 2026-09-24, diagnosis "POST VIRAL BRONCHITIS, GERD  DM" | **No sugar reading at any visit** |
| 011f5bcd-45e7-40de-afcd-6e4217b5e0ac | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 035a8857-bae1-45b2-a6b8-b956f0e58865 | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 03cf014c-6e1d-4ad9-8702-2227bb767ee6 | recorded condition (Diabetes Mellitus) | **No sugar reading at any visit** |
| 0abd37c0-70d0-4294-b20a-62af9b3258d6 | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 0aee0bf6-6deb-4a43-b177-b051a7158775 | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 0b84894f-30bb-4fb6-b280-d25183ac6ce0 | recorded condition (Diabetes Mellitus); health questionnaire; 2026-09-09, diagnosis "HT with DM with IHD with hypothyroidism"; and 1 more mentions | **No sugar reading at any visit** |
| 0c2a35b2-7b0f-4599-9ca5-66909bfe6285 | recorded condition (Diabetes Mellitus) | **No sugar reading at any visit** |
| 0ee85327-dded-4f8b-884e-c7b29efc158f | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 1123000d-f824-4e54-8d9e-2c6823f086c3 | recorded condition (Diabetes Mellitus); health questionnaire | **No sugar reading at any visit** |
| 016e4c77-97b3-415f-a621-e15a8813d31d | 2026-08-06, complaint "KCO DM report check"; 2026-08-06, diagnosis "T2dm, htn" | Not in the vitals; only from an uploaded lab report: glucose 128.4 mg/dL on 2026-08-06 (older than 90 days, so not recent) |
| 26fde3bc-f28f-4924-8095-1102ff1f5519 | health questionnaire; 2026-08-06, diagnosis "T2dm, htn, bronchial asthma"; 2026-08-21, diagnosis "Diabetic Neuropathy"; and 2 more mentions | In the vitals once only: fasting sugar 78, nonfasting sugar 130 mg/dL on 2026-09-24 |
| bd8b445c-bc70-4c42-ba93-8af0b7da478b | recorded condition (Diabetes Mellitus); health questionnaire; 2026-05-19, diagnosis "t2dm"; and 19 more mentions | In the vitals once only: sugar 134 mg/dL on 2026-05-19 (older than 90 days, so not recent): one reading in 20 visits |

## Counts

- Hb: never recorded for 32 of 33
- Sugar: never recorded for 30 of 33
- Height: never recorded for 4 of 33
- BP: never recorded for 1 of 33
- Temperature: never recorded for 1 of 33

## Visit by visit (checked again)

The clinic often makes two records on one day (e.g. one per doctor), so the
33 patients have **131 visit records on 92 dates**.

- **Every visit has vitals:** all 131 records have at least one reading.
- Records lacking each reading (of 131): BP 9, Pulse 12, SpO₂ 13,
  Temperature 14, Weight 5, Height 15, Sugar 128, Hb 131.
- **Dates with no BP at all** (in no record that day), 7 of 92:
  0017c9d8 on 2026-09-10, 2026-07-14, 2026-07-04; 011f5bcd on 2026-08-08;
  0abd37c0 on 2026-08-19; 6959e408 on 2026-07-10 and 2026-06-01.
  (6959e408 on 2026-07-14 has a second record without BP, but BP 116/76 is
  in the other record that day, so it is not missing.)

## Recent readings only (what the app uses), as of 2026-11-20

The tables above count readings from **all** visits. The app only uses a reading
while it is recent: BP and sugar 90 days, Hb 180 days, SpO₂ and pulse 30 days
(`data/time_windows.csv`, POC values). Counted that way, much more is missing,
because the latest visit of every one of the 33 is 41 to 129 days old.

- **SpO₂ and pulse:** no recent reading for any of the 33.
- **BP:** no recent reading for 11 of 33 (last visit over 90 days ago).
- **Sugar:** no recent reading for 32 of 33 (only 26fde3bc).
- **Hb:** no recent reading for 32 of 33 (only 016e4c77, from a lab report).

| Patient ID | Latest visit | Days ago | No recent reading for |
|---|---|---|---|
| 6959e408-f855-4f21-82b7-87a346012529 | 2026-10-10 | 41 | Sugar, Hb, SpO₂, Pulse |
| 0aee0bf6-6deb-4a43-b177-b051a7158775 | 2026-10-07 | 44 | Sugar, Hb, SpO₂, Pulse |
| bdbdc1f3-052a-4f33-add9-854e2cd190e7 | 2026-10-07 | 44 | Sugar, Hb, SpO₂, Pulse |
| 03cf014c-6e1d-4ad9-8702-2227bb767ee6 | 2026-10-06 | 45 | Sugar, Hb, SpO₂, Pulse |
| 00e674b6-0e41-40ad-a231-932951ef6e3f | 2026-10-03 | 48 | Sugar, Hb, SpO₂, Pulse |
| 069d26fe-5bd8-4020-8fbe-5d473d44ce83 | 2026-10-03 | 48 | Sugar, Hb, SpO₂, Pulse |
| bd8b445c-bc70-4c42-ba93-8af0b7da478b | 2026-10-01 | 50 | Sugar, Hb, SpO₂, Pulse |
| 25ce6ed8-6a49-4c60-add6-b0ef2dd43c6f | 2026-09-30 | 51 | Sugar, Hb, SpO₂, Pulse |
| 2913ad8e-3410-4015-8ed6-d57a2d5231c0 | 2026-09-30 | 51 | Sugar, Hb, SpO₂, Pulse |
| 0428b1a2-6df8-41e5-b351-56f3586184eb | 2026-09-28 | 53 | Sugar, Hb, SpO₂, Pulse |
| 30ca6dbf-b0cc-4ebd-acf4-32eca41a1f53 | 2026-09-26 | 55 | Sugar, Hb, SpO₂, Pulse |
| 00d6acb5-e338-49c8-a8cd-8983280a884e | 2026-09-24 | 57 | Sugar, Hb, SpO₂, Pulse |
| 26fde3bc-f28f-4924-8095-1102ff1f5519 | 2026-09-24 | 57 | Hb, SpO₂, Pulse |
| 01d3b1b1-47b4-4eae-a1a7-6ac8d22df9a5 | 2026-09-23 | 58 | Sugar, Hb, SpO₂, Pulse |
| 0c2a35b2-7b0f-4599-9ca5-66909bfe6285 | 2026-09-23 | 58 | Sugar, Hb, SpO₂, Pulse |
| 0575f4e7-5e61-4b90-a5c6-337523d2d91d | 2026-09-21 | 60 | Sugar, Hb, SpO₂, Pulse |
| 0d23d4bb-8e96-46cb-a847-5591a8df9e3d | 2026-09-21 | 60 | Sugar, Hb, SpO₂, Pulse |
| 03b43fae-a95a-45c0-8f61-5eebb84c6f10 | 2026-09-16 | 65 | Sugar, Hb, SpO₂, Pulse |
| 0b84894f-30bb-4fb6-b280-d25183ac6ce0 | 2026-09-16 | 65 | Sugar, Hb, SpO₂, Pulse |
| 0ee85327-dded-4f8b-884e-c7b29efc158f | 2026-09-15 | 66 | Sugar, Hb, SpO₂, Pulse |
| 0017c9d8-6747-4036-ade6-915883b5b123 | 2026-09-10 | 71 | Sugar, Hb, SpO₂, Pulse |
| 1123000d-f824-4e54-8d9e-2c6823f086c3 | 2026-09-09 | 72 | Sugar, Hb, SpO₂, Pulse |
| 15f36e5b-97f7-48e2-b8f0-7f9416992995 | 2026-08-21 | 91 | BP, Sugar, Hb, SpO₂, Pulse |
| 0abd37c0-70d0-4294-b20a-62af9b3258d6 | 2026-08-19 | 93 | BP, Sugar, Hb, SpO₂, Pulse |
| 011f5bcd-45e7-40de-afcd-6e4217b5e0ac | 2026-08-08 | 104 | BP, Sugar, Hb, SpO₂, Pulse |
| 016e4c77-97b3-415f-a621-e15a8813d31d | 2026-08-06 | 106 | BP, Sugar, SpO₂, Pulse |
| 02627342-0344-4805-a84e-2bb85daccea1 | 2026-08-03 | 109 | BP, Sugar, Hb, SpO₂, Pulse |
| 03690848-8d41-45d2-b1c1-8ef8c648044e | 2026-08-03 | 109 | BP, Sugar, Hb, SpO₂, Pulse |
| 035a8857-bae1-45b2-a6b8-b956f0e58865 | 2026-07-28 | 115 | BP, Sugar, Hb, SpO₂, Pulse |
| 021e5f6a-c381-42fd-9427-cd690857ea5a | 2026-07-27 | 116 | BP, Sugar, Hb, SpO₂, Pulse |
| 1c9068f5-6c8c-4414-b6f2-01e2430d9839 | 2026-07-25 | 118 | BP, Sugar, Hb, SpO₂, Pulse |
| 11c3ad0b-e097-4fe5-92e0-1d3c5f534a3d | 2026-07-17 | 126 | BP, Sugar, Hb, SpO₂, Pulse |
| 234c4df2-bb12-4212-a042-bc2c860c069b | 2026-07-14 | 129 | BP, Sugar, Hb, SpO₂, Pulse |

## How it was checked

1. `GET /patients/{id}/summary` for all 33: every vitals label and value, raw. The
   labels the API uses: BP, Pulse, SpO₂, Temperature, Weight, Height, Fasting Sugar,
   Non-fasting Sugar, Sugar. All were read; none was dropped. No Hb label exists.
2. `GET /patients/{id}/timeline` for all 33: the 135 "Vitals" lines match the summary
   exactly (no reading in one and not the other), and every lab result from uploaded
   reports was searched for sugar, glucose, HbA1c and haemoglobin: only 016e4c77 has any.
3. Visits with vitals = visits in the record for every patient (no visit left out).

Correction to the first version of this file: 016e4c77 was listed as missing sugar
and Hb; both are in her uploaded lab report.
