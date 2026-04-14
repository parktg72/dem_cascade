from backend.extractor.cohort import CohortCondition

def test_age_condition_sql():
    c = CohortCondition(age_min=65, age_max=99, yyyymm="202201")
    sql = c.age_where("B.BYEAR")
    assert "2022 - B.BYEAR" in sql
    assert ">= 65" in sql
    assert "<= 99" in sql

def test_icd_condition_sql():
    c = CohortCondition(icd_codes=["F00", "F001", "G30"],
                        icd_match="any", icd_positions=[1, 2])
    sql = c.icd_where()
    assert "SICK_SYM1" in sql or "SICK_SYM2" in sql
    assert "'F00'" in sql

def test_full_where_clause():
    c = CohortCondition(
        age_min=65, age_max=99, yyyymm="202201",
        icd_codes=["F00"], icd_match="any", icd_positions=[1],
        sex=None, insurance_types=None, custom_sql=None
    )
    where = c.to_where_clause(byear_col="B.BYEAR", yyyymm="202201")
    assert "WHERE" in where
    assert "F00" in where

def test_empty_conditions_gives_minimal_where():
    c = CohortCondition()
    where = c.to_where_clause(byear_col="B.BYEAR", yyyymm="202201")
    assert where.strip() != ""
    assert "1=1" in where
