"""One chart style for the whole project (colour-blind-safe colours)."""
import matplotlib.pyplot as plt
from config import FIGS

BLUE, ORANGE, AQUA, GREY = "#257de0", "#f47230", "#00b894", "#b5b5b5"
INK, SOFT = "#191919", "#666666"
RAMP3 = ["#84b9f3", "#257de0", "#0e3d7e"]           # light to dark = low to high risk

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 160, "figure.facecolor": "white", "font.size": 10.5,
    "font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "text.color": INK, "axes.labelcolor": SOFT,
    "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "axes.edgecolor": "#d0d0d0", "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": "#ececec", "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
})


def finish(fig, title, name, note=""):
    """Add the takeaway title and a source note, then save the chart for the README."""
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.text(0.01, -0.02, f"{note}  Source: LendingClub loans whose full term ended before Mar 2019.".strip(),
             fontsize=8.5, color=SOFT, ha="left", va="top")
    fig.tight_layout()
    fig.savefig(FIGS / f"{name}.png", bbox_inches="tight")
    plt.show()
