# Maps logical names to HANA table names and partition keys
TABLES = {
    # Monthly — partition key MDCARE_STRT_YYYYMM
    "tbgjme20": {"hana": "NHISBDA.HBMT_TBGJME20", "key": "MDCARE_STRT_YYYYMM", "mode": "monthly"},
    "tbgjme30": {"hana": "NHISBDA.HBMT_TBGJME30", "key": "MDCARE_STRT_YYYYMM", "mode": "monthly"},
    "tbgjme40": {"hana": "NHISBDA.HBMT_TBGJME40", "key": "MDCARE_STRT_YYYYMM", "mode": "monthly"},
    "tbgjme60": {"hana": "NHISBDA.HBMT_TBGJME60", "key": "MDCARE_STRT_YYYYMM", "mode": "monthly"},
    "population_mm": {"hana": "NHISBDA.HHDT_POPULATION_MM", "key": "STD_YYYYMM", "mode": "monthly"},
    # BFC virtual (monthly join of POPULATION_MM + HHDV_DSES_YY view)
    "bfc": {"hana": None, "key": "STD_YYYYMM", "mode": "bfc"},
    # Yearly
    "g1e":   {"hana": "NHISBDA.HMDT_G1E_RST_{yyyy}", "key": "EXMD_BZ_YYYY", "mode": "yearly"},
    "gq":    {"hana": "NHISBDA.HMDT_GQ_RST_{yyyy}",  "key": "EXMD_BZ_YYYY", "mode": "yearly"},
    "g1eq":  {"hana": "NHISBDA.HMDT_G1EQ_RST",       "key": "EXMD_BZ_YYYY", "mode": "full_filter"},
    "mcinst":{"hana": "NHISBDA.HHRT_MCINST_YY",      "key": "STD_YYYY",     "mode": "yearly"},
    "dses":  {"hana": "NHISBDA.HHDV_DSES_YY",        "key": "STD_YYYY",     "mode": "yearly"},
    # Full
    "death":           {"hana": "NHISBDA.HHDT_DEATH",  "key": None, "mode": "full"},
    "ltc_billing":     {"hana": "NHISBDA.RSVN_03",     "key": None, "mode": "full"},
    "ltc_institution": {"hana": "NHISBDA.RSVN_21",     "key": None, "mode": "full"},
    "ltc_assessment":  {"hana": "NHISBDA.RSVN_32",     "key": None, "mode": "full"},
    "ltc_needs":       {"hana": "NHISBDA.RSVN_34",     "key": None, "mode": "full"},
}

DEMENTIA_ICD = [
    "F00", "F000", "F001", "F002", "F009",
    "F01", "F010", "F011", "F012", "F013",
    "F020", "F023", "F03",
    "G300", "G301", "G308", "G309",
]

MCI_ICD = ["F067", "G3184"]

ANTIDEMENTIA_DRUG_CODES = [
    "148601ATB", "148602ATB", "148603ATB",          # Donepezil
    "224501ACH", "224502ACH", "224503ACH",
    "224504ACH", "224505ACH",                        # Rivastigmine oral
    "224506CPC", "224507CPC", "224508CPC",           # Rivastigmine patch
    "385203ACR", "385204ACR", "385205ACR",           # Galantamine
    "190001ATB", "190003ATD", "190031ALQ",           # Memantine
]

# NaSDEK 2016 crude dementia prevalence, stratified by age × sex.
# Source: 2016 전국 치매역학조사 최종보고서, 표 59 (한국 노인의 치매 조유병률,
# 전체 치매). Crude (not standardized) rates — applying standardized rates to
# NHIS populations would double-weight against the 2015 census distribution.
# Keyed by (age_lo, age_hi, sex) where sex matches NHIS SEX_TYPE:
#   "1" = male, "2" = female. Age bounds inclusive.
NASDEK_RATES = {
    (65, 69, "1"): 0.0281,
    (70, 74, "1"): 0.0315,
    (75, 79, "1"): 0.0501,
    (80, 84, "1"): 0.1465,
    (85, 120, "1"): 0.2216,
    (65, 69, "2"): 0.0196,
    (70, 74, "2"): 0.0384,
    (75, 79, "2"): 0.0868,
    (80, 84, "2"): 0.2173,
    (85, 120, "2"): 0.3534,
}

# 2008 Korean nationwide dementia survey vintage rates (sensitivity analysis).
# Retained as age-only — the 2008 NaSDEK report's sex × age joint table has
# not been re-keyed here. estimate_stage1 auto-detects the key arity.
NASDEK_RATES_2008 = {
    (65, 69): 0.036,
    (70, 74): 0.065,
    (75, 79): 0.122,
    (80, 84): 0.214,
    (85, 120): 0.376,
}
