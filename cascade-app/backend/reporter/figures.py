"""
JAMA/Lancet publication-quality figure generators.
All figures saved as PNG (300dpi) and TIFF (600dpi).
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, List
import matplotlib
matplotlib.use("Agg")  # non-interactive backend for server use
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from backend.analysis.cascade import CascadeResult
from backend.reporter.styles import apply_style, get_colors, WIDTHS


def _save_both(fig: plt.Figure, base_path: Path) -> None:
    """Save figure as PNG (300dpi) and TIFF (600dpi)."""
    base_path = Path(base_path)
    fig.savefig(base_path, dpi=300, bbox_inches="tight", facecolor="white")
    tiff_path = base_path.with_suffix(".tiff")
    fig.savefig(tiff_path, dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_waterfall(
    results: List[CascadeResult],
    out_path: Path,
    journal: str = "jama",
    width: str = "full",
) -> None:
    """
    Fig 1: Cascade Waterfall — horizontal bar chart showing each stage N and %.
    Width: full page (17.8cm). Height auto-scales to stage count.
    """
    apply_style(journal)
    colors = get_colors(journal)
    fig_w = WIDTHS.get(width, WIDTHS["full"])
    fig_h = max(3.0, len(results) * 0.6)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    labels = [r.label for r in results]
    values = [r.pct_prev for r in results]
    ns = [r.n for r in results]
    ci_los = [r.pct_ci_lo for r in results]
    ci_his = [r.pct_ci_hi for r in results]

    y_pos = list(range(len(results)))
    bar_colors = [colors[i % len(colors)] for i in range(len(results))]

    bars = ax.barh(y_pos, values, color=bar_colors, alpha=0.85, height=0.6)

    # Error bars (CI) — clamp to zero to avoid negative error bar values
    # (can occur when screened > estimated prevalence, pushing pct_prev > 100)
    xerr_lo = [max(0.0, v - lo) for v, lo in zip(values, ci_los)]
    xerr_hi = [max(0.0, hi - v) for v, hi in zip(values, ci_his)]
    ax.errorbar(values, y_pos, xerr=[xerr_lo, xerr_hi],
                fmt="none", color="black", capsize=3, linewidth=0.8)

    # Annotations: N and %
    for i, (bar, r) in enumerate(zip(bars, results)):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f"n={r.n:,} ({r.pct_prev:.1f}%)",
                va="center", ha="left", fontsize=6)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.set_xlabel("% of Estimated Prevalent Population")
    ax.set_title("Cascade of Care — Dementia Management in South Korea",
                 fontweight="bold", pad=8)
    ax.set_xlim(0, 115)
    ax.invert_yaxis()

    fig.tight_layout()
    _save_both(fig, out_path)


def fig_timeseries(
    series: Dict[int, List[CascadeResult]],
    out_path: Path,
    journal: str = "jama",
    stages: List[int] | None = None,
    width: str = "full",
) -> None:
    """
    Fig 2: Annual Time Series — multi-line plot of cascade stages over years.
    """
    apply_style(journal)
    colors = get_colors(journal)
    fig_w = WIDTHS.get(width, WIDTHS["full"])

    fig, ax = plt.subplots(figsize=(fig_w, 4.0))

    years = sorted(series.keys())
    # Collect all stage indices present
    all_stages = stages or sorted({r.stage for yr in series.values() for r in yr})

    for idx, stage_num in enumerate(all_stages):
        ys, pcts = [], []
        for yr in years:
            stage_results = [r for r in series[yr] if r.stage == stage_num]
            if stage_results:
                ys.append(yr)
                pcts.append(stage_results[0].pct_prev)
        if ys:
            label = next((r.label for yr in series.values()
                         for r in yr if r.stage == stage_num), f"Stage {stage_num}")
            ax.plot(ys, pcts, marker="o", markersize=3,
                    color=colors[idx % len(colors)], label=label, linewidth=1.2)

    ax.set_xlabel("Year")
    ax.set_ylabel("% of Estimated Prevalent Population")
    ax.set_title("Annual Cascade Trends (2009–2023)", fontweight="bold")
    ax.legend(loc="upper right", frameon=False, fontsize=6)

    fig.tight_layout()
    _save_both(fig, out_path)


def fig_forest(
    regression_results,
    out_path: Path,
    journal: str = "jama",
    title: str = "Predictors of Dropout",
    width: str = "full",
) -> None:
    """Fig 3: Forest plot of logistic regression results (OR + 95% CI)."""
    apply_style(journal)
    colors = get_colors(journal)
    fig_w = WIDTHS.get(width, WIDTHS["full"])

    if not regression_results:
        fig, ax = plt.subplots(figsize=(fig_w, 2))
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        _save_both(fig, out_path)
        return

    labels = [r.covariate for r in regression_results]
    ors = [r.or_val for r in regression_results]
    ci_los = [r.ci_lo for r in regression_results]
    ci_his = [r.ci_hi for r in regression_results]

    fig_h = max(3.0, len(labels) * 0.35)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    y_pos = list(range(len(labels)))

    ax.scatter(ors, y_pos, color=colors[0], s=20, zorder=3)
    for i, (lo, hi) in enumerate(zip(ci_los, ci_his)):
        ax.plot([lo, hi], [i, i], color=colors[0], linewidth=0.8)

    ax.axvline(x=1.0, color="black", linestyle="--", linewidth=0.8, alpha=0.7)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=6)
    ax.set_xlabel("Odds Ratio (95% CI)")
    ax.set_title(title, fontweight="bold")
    ax.set_xscale("log")
    ax.invert_yaxis()

    fig.tight_layout()
    _save_both(fig, out_path)


def fig_its(its_result, out_path: Path, journal: str = "jama",
            width: str = "full") -> None:
    """Fig 4: ITS policy effect — placeholder for segmented regression plot."""
    apply_style(journal)
    fig_w = WIDTHS.get(width, WIDTHS["full"])
    fig, ax = plt.subplots(figsize=(fig_w, 3.5))
    ax.set_title(f"ITS Policy Effect — Breakpoint: {its_result.breakpoint if its_result else 'N/A'}",
                 fontweight="bold")
    ax.text(0.5, 0.5, "ITS visualization requires time series data",
            ha="center", va="center", transform=ax.transAxes)
    fig.tight_layout()
    _save_both(fig, out_path)


def fig_equity(did_results, out_path: Path, journal: str = "jama",
               width: str = "full") -> None:
    """Fig 5: Equity gap (DiD) — side-by-side cascade comparison."""
    apply_style(journal)
    fig_w = WIDTHS.get(width, WIDTHS["full"])
    fig, ax = plt.subplots(figsize=(fig_w, 3.5))
    ax.set_title("Equity Gap — Difference-in-Differences", fontweight="bold")
    ax.text(0.5, 0.5, "DiD visualization requires stratified cascade data",
            ha="center", va="center", transform=ax.transAxes)
    fig.tight_layout()
    _save_both(fig, out_path)
