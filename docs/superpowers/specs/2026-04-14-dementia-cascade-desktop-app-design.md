# Design Spec: Dementia Cascade of Care — Desktop App

**Date**: 2026-04-14  
**Study**: The Dementia Cascade of Care in South Korea — A Nationwide Population-Based Study Using the NHIS Database  
**Target journals**: JAMA, The Lancet  

---

## 1. Overview

A desktop application that:
1. Connects to SAP HANA DB (NHIS research DB, offline/on-premise)
2. Defines a cohort via condition builder → extracts monthly partitioned Parquet files to local HDD
3. Runs 8-stage Cascade of Care analysis + statistical models (logistic regression, ITS, DiD)
4. Exports JAMA/Lancet-quality figures (PNG/TIFF), tables (Word), and supplementary (PDF)

---

## 2. Architecture

### Stack

| Layer | Technology |
|-------|-----------|
| UI shell | Electron |
| Frontend | React |
| Backend | Python FastAPI (localhost:8765) |
| DB client | hdbcli (SAP HANA Python client) |
| Data storage | Apache Parquet (pyarrow) |
| Analysis | pandas, duckdb, statsmodels, scipy, lifelines |
| Visualization | matplotlib, seaborn, forestplot |
| Report output | python-docx, reportlab |

### Process model

```
Electron shell
  └── spawns Python FastAPI process (localhost:8765)
       └── React frontend communicates via HTTP REST + SSE (progress streaming)
```

### Local HDD folder structure

```
/cascade_data/
├── cohort/
│   ├── 200901.parquet      # monthly target population (INDI_DSCM_NO + demographics)
│   └── ...
├── bfc/
│   ├── 200901.parquet      # POPULATION_MM + DSES_YY monthly join
│   └── ...
├── claims/
│   ├── tbgjme20/YYYYMM.parquet
│   ├── tbgjme30/YYYYMM.parquet
│   ├── tbgjme40/YYYYMM.parquet
│   └── tbgjme60/YYYYMM.parquet
├── checkup/
│   ├── g1eq_2002_2017.parquet   # HMDT_G1EQ_RST (combined, single file)
│   ├── g1eq_2018.parquet        # G1E + GQ merged per year
│   └── ...
├── death/
│   └── death.parquet
├── ltc/
│   ├── ltc_billing.parquet      # RSVN_03
│   ├── ltc_institution.parquet  # RSVN_21
│   ├── ltc_assessment.parquet   # RSVN_32
│   └── ltc_needs.parquet        # RSVN_34
└── output/
    └── cascade_JAMA_YYYYMMDD/
        ├── figures/
        ├── tables/
        └── supplementary/
```

---

## 3. Module 1 — Extractor

### 3.1 Extraction strategy by table

| Table | Unit | Partition key | Notes |
|-------|------|--------------|-------|
| `HBMT_TBGJME20` | Monthly | `MDCARE_STRT_YYYYMM` | Up to 204 files (17yr × 12mo) |
| `HBMT_TBGJME30` | Monthly | `MDCARE_STRT_YYYYMM` | |
| `HBMT_TBGJME40` | Monthly | `MDCARE_STRT_YYYYMM` | |
| `HBMT_TBGJME60` | Monthly | `MDCARE_STRT_YYYYMM` | |
| `HHDT_POPULATION_MM` | Monthly | `STD_YYYYMM` | BFC join source |
| BFC (virtual) | Monthly | `STD_YYYYMM` | POPULATION_MM + HHDV_DSES_YY view join |
| `HMDT_G1EQ_RST` | Full (once) | — | 2002–2017 combined |
| `HMDT_G1E_RST_{YYYY}` | Yearly | filename year | 2018–2024 checkup |
| `HMDT_GQ_RST_{YYYY}` | Yearly | filename year | 2018–2024 questionnaire, JOIN with G1E |
| `HHRT_MCINST_YY` | Yearly | `STD_YYYY` | Medical institution |
| `HHDT_DEATH` | Full (once) | — | |
| `RSVN_03` | Full (once) | — | LTC billing |
| `RSVN_21` | Full (once) | — | LTC institution |
| `RSVN_32` | Full (once) | — | LTC needs assessment |
| `RSVN_34` | Full (once) | — | LTC needs survey |

### 3.2 Extraction workflow

```
Step 1: Cohort Condition Builder → monthly TARGET extraction
        Cohort conditions (age, ICD, insurance, region) injected as WHERE clauses
        into HANA SELECT query — no write access to HANA required.
        Output: cohort/YYYYMM.parquet (INDI_DSCM_NO + basic demographics)
        → serves as denominator base for analysis

Step 2: All other tables extracted with same cohort WHERE conditions
        re-applied per HANA query (not via local Parquet upload).
        Claims, checkup, death, LTC each filtered at source in HANA.

Step 3: Resume support — existing Parquet files are skipped automatically
Step 4: Chunk extraction for large monthly tables (FETCH FIRST N ROWS + offset)
Step 5: Real-time progress via SSE (files completed / total files)
```

> **HHDV_DSES_YY** is the designated View used instead of base table HHDT_DSES_YY
> to prevent accidental damage to the source table. All BFC extractions
> reference the view exclusively.

### 3.3 Cohort Condition Builder

Fields:
- Age range (e.g., 65–99, derived from BYEAR and STD_YYYYMM)
- Sex (Male / Female / Both)
- Study period (YYYYMM start → YYYYMM end)
- ICD-10/KCD diagnosis codes (multi-select, OR/AND, primary/secondary position, min visit count)
- Anti-dementia drug codes (optional requirement)
- Insurance type (NHI / Medical Aid)
- Region (all / selected SGG codes)
- Custom SQL WHERE clause (advanced)

Preview: executes COUNT(*) on HANA before extraction — shows estimated cohort size.  
Cohort presets saved as JSON for reuse.

Default preset — **Dementia 65+ (Protocol Default)**:
- Age ≥ 65
- ICD: F00, F00.0, F00.1, F00.2, F00.9, F01, F01.0–F01.3, F02.0, F02.3, F03, G30.0, G30.1, G30.8, G30.9
- Min visits: outpatient ≥ 2 OR inpatient ≥ 1
- Period: 2009-01 → 2025-12

### 3.4 BFC monthly extraction logic (from bfc+population.txt)

```python
# HHDT_POPULATION_MM + HHDV_DSES_YY JOIN per month
SELECT
    B.STD_YYYYMM,
    HASH_MD5(TO_BINARY(A.INDI_DSCM_NO), TO_BINARY('{salt}')) AS INDI_DSCM_NO,
    B.SEX_TYPE, B.BYEAR, B.GAIBJA_TYPE,
    SUBSTR(B.RVSN_ADDR_CD, 1, 5) AS RVSN_ADDR_CD,
    C.CALC_CTRB_FD, C.CALC_CTRB_VTILE_FD,
    C.CNT_ID_HHHI_FD, C.CMPR_DSB_GRADE, C.MAIN_DSB_TYPE, C.INDTP_CD
FROM {target_table} A
INNER JOIN NHISBDA.HHDT_POPULATION_MM B
    ON A.INDI_DSCM_NO = B.INDI_DSCM_NO AND B.STD_YYYYMM = '{YYYYMM}'
INNER JOIN NHISBDA.HHDV_DSES_YY C
    ON A.INDI_DSCM_NO = C.INDI_DSCM_NO AND C.STD_YYYY = '{YYYY}'
WHERE B.INDI_DSCM_NO <> 0
  AND B.INDI_DSCM_NO IS NOT NULL
  AND B.INDI_DSCM_NO < 90000000
```

### 3.5 Health checkup merge logic

```python
# 2002–2017: HMDT_G1EQ_RST (single combined table, filter by year)
# 2018+: LEFT JOIN G1E (physical) + GQ (questionnaire) on INDI_DSCM_NO + EXMD_BZ_YYYY
# Output: unified schema across all years for continuous 2002–2024 time series
```

---

## 4. Module 2 — Analysis Engine

### 4.1 8-Stage Cascade definitions

| Stage | Label | Data source | Key logic |
|-------|-------|-------------|-----------|
| 1 | Estimated Prevalent Population | cohort/ + NaSDEK rates | Age-sex specific rates × monthly population |
| 2 | Screened | checkup/ | KDSQ-P or KDSQ-C present |
| 3 | Screen-Positive | checkup/ | KDSQ-C ≥ 6 (configurable: ≥4/≥6/≥8) |
| 4 | Diagnostic Evaluation | claims/ | NR/NP visit OR neuropsychological test OR brain imaging within 12mo post screen-positive |
| 5 | Formally Diagnosed | claims/ | ICD F00-F03/G30 + visit criteria; Strict adds anti-dementia Rx |
| 6 | Treatment Initiated | claims/ | First anti-dementia Rx within 180d of diagnosis (configurable: 180d/365d) |
| 7 | Treatment Sustained | claims/ | MPR ≥ 80% at 6mo and 12mo (configurable: 50%/70%/80%) |
| 8 | LTC Integration | ltc/ | Grade 5 or Cognitive support grade |

NaSDEK prevalence rates: 65–69: 4.2%, 70–74: 8.0%, 75–79: 14.5%, 80–84: 24.0%, 85+: 41.5%

### 4.2 Anti-dementia drug codes

| Drug | ATC | Key codes |
|------|-----|-----------|
| Donepezil | N06DA02 | 148601ATB, 148602ATB, 148603ATB |
| Rivastigmine (oral) | N06DA03 | 224501–224505ACH |
| Rivastigmine (patch) | N06DA03 | 224506–224508CPC |
| Galantamine | N06DA04 | 385203–385205ACR |
| Memantine | N06DX01 | 190001ATB, 190003ATD |

### 4.3 Statistical models

**A. Cascade metrics per stage**
- N, % of previous stage, cumulative % of Stage 1
- 95% CI (Wilson method)
- Computed per year (2009–2025) and for index cross-section (2022, provisional: the latest index year whose follow-up completes within the 2025-12-31 data cut under the observation contract's 910-day upper bound. That bound is not derived from the stage definitions — the windows start from different events and Stage 8 has no window — so the index year is recomputed once contract and definitions are reconciled. Which stage is truncated differs by year; see 부록 1's completion table)

**B. Multivariable logistic regression**
- Outcome: dropout at each stage transition (e.g., Stage 3→4)
- Covariates: age group, sex, income quintile, region, CCI, comorbidities (HTN, DM, depression, stroke, PD), BMI, smoking, alcohol
- Output: OR, 95% CI, p-value → forest plot + Word table

**C. Interrupted Time Series (ITS)**
- Model: Y_t = β0 + β1·t + β2·D_t + β3·(t−T0)·D_t + ε_t
- Breakpoints: 2017-09 (policy), 2017-10 (neuropsych coverage), 2018 (MRI coverage + cognitive support grade)
- SE correction: Newey-West (autocorrelation)
- Output: level change, trend change, p-value → segmented line plot

**D. Difference-in-Differences (DiD)**
- Treated: low income (quintile 1–2) + rural
- Control: high income (quintile 9–10) + metropolitan
- Output: ATT, 95% CI → parallel trends plot + DiD table

**E. Sensitivity analyses**
1. Dementia definition: Strict vs Broad
2. NaSDEK prevalence: 2008 / 2012 / 2017 survey
3. KDSQ-C cutoff: ≥4 / ≥6 / ≥8
4. MPR threshold: ≥50% / ≥70% / ≥80%
5. Treatment initiation window: 180d vs 365d
6. MCI inclusion (F06.7, G31.84)
7. Competing risk (death) correction

### 4.4 Analysis runtime engine

DuckDB used for in-memory SQL queries over local Parquet files — enables fast ad-hoc filtering without loading full datasets into RAM.

---

## 5. Module 3 — Reporter

### 5.1 Figures

| Figure | Type | Format |
|--------|------|--------|
| Fig 1: Cascade Waterfall | Horizontal bar (step) | PNG 300dpi + TIFF 600dpi |
| Fig 2: Annual Time Series | Multi-line + ITS overlay | PNG 300dpi + TIFF 600dpi |
| Fig 3: Subgroup Forest Plot | Forest plot per stage | PNG 300dpi + TIFF 600dpi |
| Fig 4: ITS Policy Effect | Segmented regression | PNG 300dpi + TIFF 600dpi |
| Fig 5: Equity Gap (DiD) | Side-by-side cascade | PNG 300dpi + TIFF 600dpi |

Journal style options: JAMA, Lancet, BMJ, Grayscale  
Font: Helvetica, 8pt axis labels  
Width: single column (8.7cm) or full page (17.8cm)

### 5.2 Tables (Word .docx)

| Table | Content |
|-------|---------|
| Table 1 | Baseline characteristics of study population |
| Table 2 | Cascade of Care — primary results (2022 cross-section) |
| Table 3 | Annual cascade trends (2009–2025) |
| Table 4 | Multivariable logistic regression — predictors of dropout |
| Table 5 | ITS results — policy effect on each cascade stage |
| Table S1–S7 | Sensitivity analyses |

### 5.3 Output package

```
/output/cascade_JAMA_YYYYMMDD/
├── figures/         ← PNG (300dpi) + TIFF (600dpi)
├── tables/          ← .docx per table
├── supplementary/   ← combined .pdf
└── analysis_log.txt ← reproducibility log (parameters, versions, timestamps)
```

---

## 6. UI Screens

1. **Dashboard** — extraction status, analysis status, quick stats
2. **DB Connection** — host, port, username, password, test connection
3. **Cohort Builder** — condition form, preview count, save/load presets
4. **Extractor** — table checklist, date range, progress bars, resume
5. **Analysis** — parameter configuration, run, progress, results summary
6. **Report Builder** — figure preview, journal style selector, export

---

## 7. Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Storage format | Parquet | 5–10× compression vs CSV, fast columnar queries |
| Query engine | DuckDB | SQL over local Parquet without loading full files into RAM |
| Extraction granularity | Monthly cohort → monthly tables | Matches NHIS partitioning, limits HANA resource use |
| HANA write access | Not required | Cohort conditions injected as WHERE clauses in SELECT |
| Checkup schema | Unified 2002–2024 | G1EQ (2002–2017) + G1E+GQ merge (2018+) with common column schema |
| UI language | English | JAMA/Lancet submission ready |
| Progress streaming | SSE (Server-Sent Events) | Real-time per-file progress without polling |

---

## 8. Out of Scope

- Cloud deployment
- Multi-user / server mode
- NHIS data upload or remote write operations
- Causal inference beyond ITS and DiD
