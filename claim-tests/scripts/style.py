"""Shared matplotlib style for the claim-test figures (dark page)."""
import matplotlib.pyplot as plt
C = ["#ffc428", "#5fb4ff", "#5fe08a", "#ff8a80", "#c792ea", "#7fdbca", "#f78c6c", "#c3e88d"]


def apply():
    plt.rcParams.update({"figure.facecolor": "#0d1016", "axes.facecolor": "#111620", "savefig.facecolor": "#0d1016",
                         "text.color": "#dde3ec", "axes.labelcolor": "#dde3ec", "xtick.color": "#b8c2d0", "ytick.color": "#b8c2d0",
                         "axes.edgecolor": "#3a4456", "grid.color": "#263042", "axes.grid": True, "font.size": 11,
                         "legend.facecolor": "#151a23", "legend.edgecolor": "#3a4456", "axes.titlesize": 12})
