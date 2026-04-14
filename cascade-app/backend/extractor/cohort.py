from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class CohortCondition:
    age_min: int = 0
    age_max: int = 120
    yyyymm: str = ""
    sex: Optional[str] = None             # "1"=male, "2"=female, None=both
    icd_codes: List[str] = field(default_factory=list)
    icd_match: str = "any"               # "any" | "all"
    icd_positions: List[int] = field(default_factory=lambda: [1, 2])
    min_outpatient_visits: int = 0
    min_inpatient_visits: int = 0
    require_drug: bool = False
    insurance_types: Optional[List[str]] = None
    custom_sql: Optional[str] = None

    def age_where(self, byear_col: str) -> str:
        yyyy = int(self.yyyymm[:4]) if self.yyyymm else 2022
        return (f"({yyyy} - {byear_col} >= {self.age_min} "
                f"AND {yyyy} - {byear_col} <= {self.age_max})")

    def icd_where(self) -> str:
        if not self.icd_codes:
            return ""
        codes_sql = ", ".join(f"'{c}'" for c in self.icd_codes)
        cols = [f"SICK_SYM{i}" for i in self.icd_positions]
        parts = [f"{col} IN ({codes_sql})" for col in cols]
        join = " OR " if self.icd_match == "any" else " AND "
        return f"({join.join(parts)})"

    def to_where_clause(self, byear_col: str, yyyymm: str) -> str:
        self.yyyymm = yyyymm
        parts: list[str] = []

        # Only apply age filter when non-default bounds are set
        if self.age_min != 0 or self.age_max != 120:
            age = self.age_where(byear_col)
            if age:
                parts.append(age)

        icd = self.icd_where()
        if icd:
            parts.append(icd)

        if self.sex:
            parts.append(f"SEX_TYPE = '{self.sex}'")

        if self.insurance_types:
            types = ", ".join(f"'{t}'" for t in self.insurance_types)
            parts.append(f"GAIBJA_TYPE IN ({types})")

        if self.custom_sql:
            parts.append(f"({self.custom_sql})")

        if not parts:
            parts.append("1=1")

        return "WHERE " + " AND ".join(parts)
