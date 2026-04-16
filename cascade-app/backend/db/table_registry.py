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

NASDEK_RATES = {
    (65, 69): 0.042,
    (70, 74): 0.080,
    (75, 79): 0.145,
    (80, 84): 0.240,
    (85, 120): 0.415,  # 85+ open-ended per NaSDEK
}
