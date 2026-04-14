"""
Journal-quality matplotlib style definitions for JAMA, Lancet, BMJ, and Grayscale.
All styles follow single-column (8.7cm) or full-page (17.8cm) width conventions.
"""
from __future__ import annotations
import matplotlib as mpl

JOURNAL_STYLES = {
    "jama": {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.8,
        "lines.linewidth": 1.2,
        "patch.linewidth": 0.8,
        "grid.linewidth": 0.5,
        "grid.alpha": 0.4,
        "axes.grid": True,
        "axes.grid.axis": "y",
    },
    "lancet": {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 1.0,
        "lines.linewidth": 1.5,
        "axes.grid": False,
    },
    "bmj": {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "font.size": 9,
        "axes.labelsize": 9,
        "axes.titlesize": 10,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
    },
    "grayscale": {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "image.cmap": "gray",
        "axes.prop_cycle": mpl.cycler(color=["#000000","#444444","#888888","#aaaaaa","#cccccc"]),
    },
}

# Color palettes for each journal style
COLORS = {
    "jama": ["#003087", "#CC0000", "#006400", "#FF8C00", "#800080"],
    "lancet": ["#ED1C24", "#003087", "#00843D", "#FF8200", "#7B2D8B"],
    "bmj": ["#003A5D", "#C8102E", "#007A53", "#FF6900", "#6B2C91"],
    "grayscale": ["#000000", "#444444", "#888888", "#aaaaaa", "#cccccc"],
}

# Width presets in inches (converted from cm)
WIDTHS = {
    "single": 8.7 / 2.54,   # single column ~3.43in
    "full": 17.8 / 2.54,    # full page ~7.01in
}


def apply_style(journal: str = "jama") -> None:
    """Apply journal-specific rcParams globally."""
    style = JOURNAL_STYLES.get(journal, JOURNAL_STYLES["jama"])
    mpl.rcParams.update(style)


def get_colors(journal: str = "jama") -> list:
    return COLORS.get(journal, COLORS["jama"])
