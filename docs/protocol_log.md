# Study protocol (draft, written before outcome analysis)

## Working title
Opportunistic host biomarkers on routine chest CT and overall survival in non-small cell lung cancer:
a multi-cohort study using automated segmentation.

## Question
Do patient-level ("host") measurements that are already present on every planning or diagnostic chest
CT — emphysema, cardiac/aortic calcium, vertebral bone density and back-muscle quantity/quality —
predict overall survival (OS) beyond the standard clinical model (age, sex, stage, histology)
and tumour volume?

Why this is new: almost all NSCLC CT survival work models the tumour (radiomics). The tumour signal on
Lung1 is weak once clinical factors are included (published C-index ~0.62-0.66). Non-cancer deaths and
frailty are a large part of mortality in this older, smoking population, and these markers are
measured fully automatically with an open tool (TotalSegmentator), so the method is reproducible.

## Data (all public, TCIA)
| Role | Cohort | n | Treatment | Outcome |
|---|---|---|---|---|
| Development | NSCLC-Radiomics (Lung1) | 422 | radio(chemo)therapy, mostly stage III | OS (373 events) |
| External validation | NSCLC-Radiogenomics | 211 | surgery, mostly stage I-II | OS (63 events) + RFS |
| Segmentation-only check | NSCLC-Radiomics-Genomics (Lung3) | 89 | — | no outcome |

## Exposures (pre-specified; computed by /mnt/data2/code/host_biomarkers/extract.py)
1. Emphysema: %LAA < -950 HU, 15th percentile lung HU (tumour + 5 mm excluded).
2. Cardiac calcium (Agatston-like proxy around TotalSegmentator heart mask) and aortic calcium volume —
   non-contrast scans only (all of Lung1; ~50% of Radiogenomics).
3. Bone: median trabecular HU of vertebral body, T12 (fallback T11, T10, L1); mean over thoracic bodies.
4. Muscle: erector spinae (autochthon) area and mean HU at the same level.
5. (Academic licence, activated 2026-12-20) tissue_types: subcutaneous fat, torso fat, skeletal muscle
   area + density at T4 mid-slice and at the bone level; coronary_arteries: true coronary Agatston score.
Primary model set: emphysema, T4 muscle area, T4 muscle HU, T4 subcutaneous fat, thoracic bone HU.
Secondary: coronary calcium (unenhanced scans only).

## Analysis plan
- Primary: Cox models in Lung1.
  M0 = age + sex + stage (+ histology); M1 = M0 + log tumour volume; M2 = M1 + host markers.
  Report HRs per SD, likelihood-ratio test M2 vs M1, Harrell C and time-dependent AUC (2-year),
  optimism-corrected by 500 bootstrap resamples.
- Missing data: multiple imputation (clinical); host markers missing because of scan coverage
  reported, complete-case sensitivity analysis.
- External validation: apply frozen Lung1 coefficients to Radiogenomics (calibration slope, C).
  Different population (surgical, early stage) — report as transportability, not a pooled model.
- Segmentation QC: visual review of random 5% + all outliers (>3 SD); Lung3 used to check
  robustness across scanners.
- Reporting: TRIPOD+AI checklist; code and features released.

## Known limitations to state up front
- Non-gated CT: calcium score is a proxy (validated in literature as ordinal categories).
- No height → muscle area not indexed (sensitivity: adjust for sex; use muscle HU).
- No cause of death → cannot separate cancer vs non-cancer mortality.
- Radiogenomics is small for validation (63 deaths).
- Contrast: the DICOM contrast tag is EMPTY for many contrast-enhanced Lung1 scans (pilot: 3/5 had
  aortic blood 139-240 HU). Contrast is therefore detected from the image (aortic blood median > 100 HU).
  Calcium markers are computed on unenhanced scans only; contrast status is a covariate for bone/muscle HU.

## Run log
- 2026-12-20: pilot 5 Lung1 patients OK (~80 s/patient on Quadro RTX 5000). Full run of 722 started
  (logs/full_*.log; logs/full_status.txt says ALL_FINISHED when done). Resumable: rerun run_all.sh.
- 2026-12-20: licensed tasks added; 3 parallel GPU workers (4 ran out of GPU memory), ~1 patient/min.
  Segmentation QC vs Lung1 manual RT contours (first 40 pts): Dice lungs 0.97, heart 0.83,
  spinal cord 0.85, oesophagus 0.79. finish.sh runs qc_dice.py + analyze.py (500 bootstraps)
  automatically when the run ends -> results/results.md.
- 2026-12-20 19:31: run killed by systemd-oomd (memory pressure; it closed the whole GNOME Terminal tab,
  48 processes). Also, from ~patient 20 per worker, every patient failed with "CUDA driver error: invalid
  argument" / CUDACachingAllocator assert, caused by PYTORCH_CUDA_ALLOC_CONF=expandable_segments on NVIDIA
  driver 470. State at kill: Lung1 56/422, Radiogenomics 4/211 complete.
- 2026-12-21 11:05: expandable_segments removed, N=2 workers; relaunched as user services
  host-biomarkers-run (MemoryMax 44G) and host-biomarkers-finish, outside any terminal. Old logs in logs/old/run1_dec20/.
- 2026-12-21 21:31: run killed again by systemd-oomd (user-session memory pressure 50.9%) right after moving from
  Lung1 to Radiogenomics with 2 workers. Lung1 was complete (422/422, 0 errors); Radiogenomics 25/211.
- 2026-12-22 12:25: relaunched with N=1 worker (large Radiogenomics volumes). Old logs in logs/old/run2_dec21/.
- 2026-12-22 12:42: restarted with DATASETS="radiogenomics lung3" (Lung1 already complete; avoids ~2 h re-walk of 422 finished patients). finish.sh/analyze.py still use all datasets.
- 2026-12-22 13:40: extract.py now skips patients that already have features.json (HB_RECOMPUTE=1 forces recompute). Avoids re-walk overhead (~1.7 min/patient) in later passes. All existing features.json were produced by the current feature code (extract.py unchanged since 2026-12-20 18:11).
- 2026-12-23 07:16: run + analysis finished (Lung1 422, Radiogenomics 211, Lung3 89; 0 errors). analyze.py put contrast in M2 only; fair test with contrast in M1 too gives LR p=0.015 (df=5), C 0.579 -> 0.587. See results/fair_comparison.md. Segmentation failure to review: LUNG1-246 (lung Dice 0.04/0.15).
- 2026-12-23: clinical baseline check. Harmonized Lung1 clinical data match the TCIA raw file exactly (OS, event, age, stage, histology, N: 100%). Low clinical C is a property of the cohort: single-variable C stage 0.504, T 0.524, N 0.527, age 0.543, sex 0.525, tumour volume 0.588; median OS by stage I/II/IIIa/IIIb = 639/533/505/559 days (stage-I patients are radiotherapy, i.e. typically medically inoperable). Raw file contains non-standard codes N4 (n=3) and M3 (n=4). Not a pipeline bug; the protocol's 'published C ~0.62-0.66' needs a verified source before use.
- 2026-12-23: analyze.py corrected (contrast in M1; backup analyze.py.bak) and rerun: LR p=0.015, C 0.579->0.587. sensitivity.py written and run (200 bootstraps) -> results/sensitivity.md. Muscle density HR 0.80 holds in complete cases (p=0.028) and unenhanced scans (p=0.041) but not after excluding 16 >3 SD outliers (HR 0.87, p=0.11). Host-marker LR test: p=0.045 (no outliers), 0.078 (complete cases), 0.13 (unenhanced). CAC robust: 101-400 HR 1.73, >400 HR 1.53 vs CAC 0; adds to M2 (LR p=0.017). Contrast scans cluster in early patient IDs (62% of LUNG1-001..100 vs 4% of 301..422) and are more often stage IIIb with larger tumours -> contrast HR likely reflects era/case mix. LUNG1-246 was already outside the analysis set (missing host markers). Next: visual QC of the 16 outliers decides whether they are measurement errors.
- 2026-12-23: DECISION (before looking at any ACRIN data): ACRIN-NSCLC-FDG-PET (ACRIN 6668 / RTOG 0235, TCIA, CC BY 3.0,
  242 pts, stage IIB-III, concurrent chemoradiotherapy, 37 sites) added as a SECOND EXTERNAL VALIDATION cohort.
  The Lung1 model is frozen; ACRIN is not used for development. Feasibility check of clinical files first.
- 2026-12-23: ACRIN feasibility (clinical files + TCIA image digest in /mnt/data2/ACRIN-NSCLC-FDG-PET/clinical; no outcome
  associations examined). OS derivable for 229/251 patients (time from treatment start t1e2d; death date f1/f2e3d,
  alive -> last assessment f1/f2e1d): 175 deaths, 54 censored (median follow-up of censored 1456 d). Age/sex complete,
  stage IIB/IIIA/IIIB/other = 9/123/113/3 (codes 1-4, to confirm). No RTSTRUCT/SEG -> no tumour volume; validation will use
  frozen host score on top of ACRIN clinical model (as for Radiogenomics). Images: all 242 have CT; ~240 have a volumetric CT
  in the pre-treatment cluster (diagnostic chest CT ~185, PET/CT attenuation CT ~165); 528/2259 CT series lack a date offset.
  Selective download of pre-treatment series ~72 GB (full collection 145.5 GB).
- 2026-12-23 09:47: ACRIN pre-treatment CT download started (user service acrin-download). Selection rule in
  code/tcia_download/scripts/select_acrin_pretreatment.py: studies within 60 d of the patient's first CT/PET study, CT series
  >=40 images, no scouts/localizers. 859 series, 240/242 patients (no CT: ACRIN-...-109, -112), 70.1 GB.
  tcia_download_clean.py gained TCIA_SERIES_LIST (backup .bak). Log: code/tcia_download/logs/acrin_download.log.
  Lung1 model must be locked (visual QC of 16 outliers) BEFORE any ACRIN outcome analysis.
- 2026-12-23: Visual QC of the 16 >3 SD outliers (qc/outliers/, qc_outliers.py; 2 typical reference patients added).
  Systematic finding: ARMS-DOWN scans (humerus on the T4 slice) -> shoulder/arm muscle and fat counted in T4 tissue
  measures (median T4 muscle area 261 vs 164 cm2). Objective detector arm_position.py -> results/arm_position.csv:
  arms down at T4 in Lung1 14/422, Radiogenomics 5/207, Lung3 10/89; explains 6/16 outliers. Other outliers reviewed
  so far look physiological (obesity LUNG1-334, fatty muscle LUNG1-098, dense bone LUNG1-362) except LUNG1-018
  (dense contrast streak in the right subclavian region + contrast scan -> muscle HU 61.8 likely artefactual).
  Excluding arms-down (n=406, 359 deaths): host-marker LR p=0.0046, C 0.585->0.598; no single marker p<0.05
  (muscle area HR 0.86 p=0.08, muscle HU 0.87 p=0.10, bone HU 0.89 p=0.07). DECISION PENDING (user): primary-analysis rule.
- 2026-12-23: DECISION (user): primary analysis EXCLUDES arms-down scans (humerus > 0.5 cm2 on the T4 mid-slice,
  results/arm_position.csv), in all cohorts incl. ACRIN, decided before any ACRIN outcome analysis. The all-patients
  analysis is reported as a sensitivity analysis. The rule was identified during outlier QC (state this in the paper).
- 2026-12-23: analyze.py + sensitivity.py updated for the arms-down rule (backups analyze.py.bak2, sensitivity.py.bak; HB_INCLUDE_ARMS_DOWN=1 restores all patients). Primary Lung1 n=406, 359 deaths: C M1 0.584 -> M2 0.597, LR p=0.0046. Joint host-marker test p<0.05 in every sensitivity set except contrast-only (n=91): no outliers 0.019, complete cases 0.028, unenhanced 0.039. No single marker p<0.05. CAC: 101-400 HR 1.81, >400 HR 1.52, adds to M2 p=0.024. Radiogenomics (n=202, 63 deaths): host score HR 2.45 (0.83-7.25), p=0.1.
- 2026-12-23: ACRIN download finished: 859/859 series, 240 patients, 66 GB, 0 failures/count mismatches. Full TCIA series list saved as metadata/series_metadata_full.json (downloader overwrites series_metadata.json with the filtered list); select_acrin_pretreatment.py now reads the full list and reproduces the identical selection.
- 2026-12-23: ACRIN folder cleaned to the standard layout (clinical/file_set_1, file_set_2, original_zips; image digest -> metadata/; macOS junk removed; 43/43 clinical files kept) + README.md. Clinical key cn = number in TCIA patient ID, verified by sex (238/242 agree; mismatches cn 15, 187, 206, 237) and age (213/242 within 1 y). Stage codes confirmed: 1 IIB, 2 IIIA, 3 IIIB, 4 other.
- 2026-12-23 11:24: LUNG1 MODEL FROZEN -> model/lung1_frozen_2026-12-23.json (read-only), sha256 c2c03b41ec3b16b83572b773a47753d65075edc4f171f62b93a29112f4c34858. Contains rule, Lung1 means/SDs, M2 weights, CAC secondary model, code/input hashes. No ACRIN outcome has been examined. External validation must read only this file.
- 2026-12-23: ACRIN prepared (no outcome analysed). One CT per patient chosen from DICOM headers only by
  code/nsclc_prep/acrin_ct_candidates.py (rule in its docstring and NSCLC_ready/README.md): 239/240 patients
  (ACRIN-024: no eligible series). Converted by build_ready.py --only acrin (0 errors); Lung1/Radiogenomics/Lung3 rows
  of image_index.csv and clinical_harmonized.csv verified identical to before (backups *.bak_preacrin; the frozen
  model's recorded input hash equals the pre-ACRIN file). Clinical rows 251 (OS usable 229, 175 deaths; origin =
  first treatment). ACRIN clinical model for validation: age, sex, stage, ECOG PS (no tumour volume, histology 19/251).
  Segmentation started (systemd unit hb-acrin-seg, 1 worker, DATASETS=acrin), ~10 h.
- 2026-12-23 12:30: ACRIN CT selection rule REVISED to v2 (still before any outcome analysis): PET/CT CT preferred
  over diagnostic CT. Reason: v1 chose header-"unenhanced" diagnostic CTs for ACRIN-001/-002, but the image check
  showed aortic blood 166/253 HU (contrast tag empty); their PET/CT CTs: 39/41 HU (unenhanced). v2 changed the series
  for 67/239 patients (169 PET/CT CT, 70 diagnostic). The 3 v1 test segmentations were deleted; ACRIN rebuilt (0 errors,
  other datasets verified identical) and segmentation restarted (unit hb-acrin-seg2, ~8 min/patient, ~1.5 days).
- 2026-12-23 12:57: EXTERNAL-VALIDATION ANALYSIS PLAN LOCKED: code/host_biomarkers/validate_external.py, sha256 78c52b6f6066c635cbc438d1ebca23df8cb7d2a43cd9a77e0e9856258b09608c
  (read-only copy model/validate_external_locked_2026-12-23.py). Plan in its docstring: primary = frozen host score
  added to the cohort clinical model + contrast, 1-df LR test, success = p<0.05 and HR>1; secondary ΔC (bootstrap CI),
  calibration slope, per-marker direction, CAC (unenhanced). Sensitivity: arms-down included; ACRIN PET/CT-only,
  diagnostic-only, lossy excluded. ACRIN clinical model: age, sex, stage IIIA/IIIB, ECOG PS>=1. The script refuses to
  run unless the frozen model's hash is in this file.
  Tested on Radiogenomics (reproduces analyze.py: HR 2.45, LR p=0.10, success NOT met; ΔC +0.002 (-0.010 to +0.026);
  4/5 markers same direction as Lung1). ACRIN dry run on the first 9 patients (no outcomes): 7 PET/CT, 2 diagnostic.
  Note: marker means shift between cohorts (e.g. Radiogenomics muscle HU +1.85 Lung1-SD, ACRIN bone HU about +1.2
  Lung1-SD), from scanner and protocol differences with no phantom calibration. This is a known limitation.
- 2026-12-24 18:53: ACRIN CT selection rule REVISED to v3 (user-approved; still before any ACRIN outcome analysis; anatomy only).
  Post-segmentation QC found 7 patients (028, 048, 072, 147, 184, 209, 238) whose selected CT was the abdominal
  piece of a chest/abdomen/pelvis exam (no T1-T4 vertebrae, lung bases only): the v2 tie-break "more slices" picked
  the longer abdominal acquisition. Rule v3: the selected CT must contain the T4 vertebra and the lungs on
  TotalSegmentator; a series failing this is listed in ACRIN metadata/ct_anatomy_qc.csv and excluded, and the next-ranked
  eligible series is used (repeat until one passes). If no eligible series remains, a chest series with z-extent
  200-249 mm is accepted as a last resort (needed for ACRIN-184). ACRIN-248 (only CT = head-and-neck PET/CT CT, lung
  bases cut off) is kept but its emphysema value is set to missing (partial lungs); under the locked complete-case rule
  it therefore drops out of the primary analysis. ACRIN-047/-078 lose only a sliver of lung at the scan edge: kept.
  validate_external.py and the frozen model are unchanged.
  v3 applied: acrin_ct_candidates.py (v2 kept as .v2; outputs ct_selected_v2.csv/ct_candidates_v2.csv). Selection
  changed for exactly 8 patients: the 7 above now use the chest acquisition (5.0/3.0 mm, 245-370 mm), and ACRIN-024
  (no CT under v2) now has a last-resort CHEST PE series (232.5 mm), by the same rule. build_ready.py --only acrin
  --patients <8> (0 errors); all other rows of image_index.csv / clinical_harmonized.csv verified identical (backups
  *.bak_v2). Rejected images/segmentations archived in segs_rejected_v2/. ACRIN-248 lung features set to null in
  features.json (original kept as features.json.orig_partial_lungs). Re-segmentation: unit hb-acrin-seg3.
- 2026-12-24: re-segmentation of the 8 v3 patients done (0 errors). Anatomy QC on all 240 ACRIN: T1 and T4 present in
  all. Partial-lung rule (same as ACRIN-248): > 10,000 lung voxels on the first/last slice = lungs cut off -> lung and
  emphysema features set to missing; applies to ACRIN-024 (38,737) and ACRIN-248 (21,204). Minor edge contact kept:
  ACRIN-184 (2,405), -078 (902), -047 (344). arm_position.csv rerun: ACRIN arms-down 53/240 (other cohorts unchanged).
- 2026-12-24: ACRIN dry run (no outcomes): 237/240 with all 5 markers (missing: 024, 248 lung features by the
  partial-lung rule; 147 T4 features - stray T4 voxels on the top slice trip extract.py's existing truncated-vertebra
  check, the same rule applied to every cohort; left unchanged to keep extraction identical to the frozen model).
  Arms-down excluded 52 -> analysis set 185 before outcome filter (119 PET/CT, 66 diagnostic; 57 contrast).
  Hashes re-verified before the run: validate_external.py 78c52b6f…, frozen model c2c03b41…. Running the locked
  primary ACRIN validation now (--boot 1000).
- 2026-12-24: ACRIN EXTERNAL VALIDATION RESULT (locked plan, run once): results/validation_acrin.md.
  Primary n=172, 132 deaths: host score HR 0.69 (0.34-1.40), LR p=0.31; C 0.606 -> 0.611, ΔC +0.005 (-0.005 to
  +0.026); calibration slope 0.23. Pre-specified success NOT MET. No sensitivity set significant (arms-down included
  p=0.81; PET/CT only p=0.83; diagnostic only p=0.12, HR 0.39; lossy excluded p=0.28). Markers: muscle area, muscle HU,
  SAT same direction as Lung1 (all near null); emphysema and bone opposite (bone HR 1.21/SD, p=0.035). CAC (unenhanced,
  n=122): HR 0.93, p=0.52 - Lung1 CAC association not replicated.
- 2026-12-25: EXPLORATORY POOLED ANALYSIS planned (user-approved; written BEFORE running; labelled exploratory, not a
  validation - the ACRIN/Radiogenomics validation results stand). Script code/host_biomarkers/pooled.py.
  Question: after removing between-cohort scanner/HU offsets, do the 5 host markers carry survival information, and
  is the effect consistent across cohorts? Cohorts with outcomes: Lung1, Radiogenomics, ACRIN (Lung3 has none).
  Same patient sets as the primary analyses (arms-down excluded, all 5 markers present, OS > 0).
  Model: Cox stratified by cohort (own baseline hazard per cohort); each marker z-scored WITHIN its cohort; each
  cohort's own clinical covariates as cohort-specific terms (Lung1: age, sex, stage, histology; Radiogenomics: age,
  sex, pT, pN; ACRIN: age, sex, stage, ECOG PS) + contrast flag; no tumour volume (ACRIN has none); penalizer 0.01.
  A) all 3 cohorts: 5 markers with common effects, joint 5-df LR test; HR per within-cohort SD each.
  B) KEY: Radiogenomics + ACRIN only (independent of the development data), same test.
  C) heterogeneity: marker x cohort interactions (10-df LR test) and per-cohort marker HRs.
  D) sensitivity: A and B with arms-down scans included.
  E) CAC (unenhanced only): log(1+Agatston) z-scored within cohort, same stratified model, all 3 and without Lung1.
  Interpretation fixed now: B joint p < 0.05 with C heterogeneity p >= 0.05 = "real but non-transportable (scale)
  signal"; B p >= 0.05 = "no evidence of signal outside Lung1".
- 2026-12-25: POOLED EXPLORATORY RESULT (results/pooled_exploratory.md, run once as planned). A all cohorts (n=781,
  554 deaths): joint p=0.0027. B without Lung1 (n=374, 195 deaths): joint p=0.087 -> by the pre-set rule "no evidence
  of signal outside Lung1". Heterogeneity 10-df p=0.21 (low power). Pattern: body-composition markers (T4 muscle area,
  muscle HU, SAT) HR < 1 in all 3 cohorts (pooled 0.87/0.87/0.90, each p < 0.05); emphysema and bone inconsistent
  (bone HR 1.25 in ACRIN). Arms-down included: A p=0.012, B p=0.21. CAC: Lung1-driven (without Lung1 HR 1.00, p=0.98).
  Any body-composition-only analysis would be post hoc (hypothesis-generating) and must be labelled so.
- 2026-12-25: systematic literature search done (PubMed via E-utilities, 13 queries, 810 records; plus research
  full-text index). Methods, counts, evidence table and novelty assessment: literature/REVIEW.md. Embase/Scopus not yet
  searched (no access) - to do before submission.
- 2026-12-25: Manuscript review round 1 (simulated reviewers). User decision: add descriptive acquisition tables and POST HOC analyses requested by reviewers, in a new script code/host_biomarkers/posthoc_round1.py writing results/posthoc_round1.md and results/acquisition_by_cohort.csv. Locked validation results, frozen model and locked script are NOT changed; every new number is labelled post hoc in the paper. User also confirmed the disclosure that Radiogenomics outcomes were analysed before the freeze.
