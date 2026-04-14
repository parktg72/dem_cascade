"""
Output package builder — assembles figures/tables/supplementary into a dated output directory.
"""
from __future__ import annotations
from datetime import datetime
from pathlib import Path
import platform
import sys


def build_output_package(base_output_dir: Path, run_params: dict | None = None) -> Path:
    """
    Create a timestamped output directory:
      {base_output_dir}/cascade_JAMA_{YYYYMMDD}/
        figures/
        tables/
        supplementary/
        analysis_log.txt

    Returns the output directory path.
    """
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(base_output_dir) / f"cascade_JAMA_{ts}"

    for sub in ["figures", "tables", "supplementary"]:
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    # Write reproducibility log
    log_path = out_dir / "analysis_log.txt"
    with open(log_path, "w") as f:
        f.write(f"Dementia Cascade of Care — Analysis Log\n")
        f.write(f"Generated: {datetime.now().isoformat()}\n")
        f.write(f"Python: {sys.version}\n")
        f.write(f"Platform: {platform.platform()}\n")
        if run_params:
            f.write("\n--- Parameters ---\n")
            for k, v in run_params.items():
                f.write(f"{k}: {v}\n")

    return out_dir
