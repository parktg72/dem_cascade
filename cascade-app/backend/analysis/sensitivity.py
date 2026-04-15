from __future__ import annotations
from pathlib import Path
from typing import Dict, List
from backend.analysis.cascade import CascadeResult, compute_cascade_year


SENSITIVITY_CONFIGS = {
    "strict_dementia": {
        "description": "Strict dementia definition (ICD + anti-dementia Rx)",
        "require_drug": True,
    },
    "broad_dementia": {
        "description": "Broad dementia definition (ICD only)",
        "require_drug": False,
    },
    "nasdek_2008": {
        "description": "NaSDEK 2008 survey prevalence rates",
        "nasdek_year": 2008,
    },
    "kdsq_cutoff_4": {
        "description": "KDSQ-C cutoff >= 4",
        "kdsq_cutoff": 4,
    },
    "kdsq_cutoff_8": {
        "description": "KDSQ-C cutoff >= 8",
        "kdsq_cutoff": 8,
    },
    "mpr_50": {
        "description": "MPR threshold 50%",
        "mpr_threshold": 0.50,
    },
    "treatment_window_365": {
        "description": "Treatment initiation window 365 days",
        "treatment_window_days": 365,
    },
    "death_exclusion": {
        "description": "Competing-risk: exclude decedents before each stage",
        "death_exclusion": True,
    },
}


def run_sensitivity(
    data_dir: Path,
    year: int,
    base_kdsq_cutoff: int = 6,
    base_mpr: float = 0.80,
    base_window: int = 180,
) -> Dict[str, List[CascadeResult]]:
    """
    Run all sensitivity analyses and return dict of config_name -> cascade results.
    """
    results: Dict[str, List[CascadeResult]] = {}

    for config_name, config in SENSITIVITY_CONFIGS.items():
        cascade = compute_cascade_year(
            data_dir=data_dir,
            year=year,
            kdsq_cutoff=config.get("kdsq_cutoff", base_kdsq_cutoff),
            mpr_threshold=config.get("mpr_threshold", base_mpr),
            treatment_window_days=config.get("treatment_window_days", base_window),
            require_drug=config.get("require_drug", True),
            nasdek_year=config.get("nasdek_year"),
            death_exclusion=config.get("death_exclusion", False),
        )
        results[config_name] = cascade

    return results
