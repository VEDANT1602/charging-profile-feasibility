"""Render an exact counterexample from the archived discrete loads."""

import itertools
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from run import alternatives

ROOT = Path(__file__).resolve().parent


def main():
    witness = json.loads((ROOT / "witnesses.json").read_text(encoding="utf-8"))["passes_conditional"]
    target = np.asarray(witness["profile"])
    nearest = np.asarray(witness["nearest"])
    options = alternatives(witness["jobs"], len(target))
    feasible = {tuple(np.sum(s, axis=0)) for s in itertools.product(*options)}
    assert tuple(nearest) in feasible and tuple(target) not in feasible
    # Choose the closest pair giving this midpoint, breaking ties lexicographically.
    _, a, b = min((int(abs(target - x).sum()), x, tuple(2 * target - x))
                  for x in feasible if tuple(2 * target - x) in feasible)
    data = np.asarray([a, b, target, nearest])
    labels = ["Deliverable A", "Deliverable B", "Promised mean", "Nearest repair"]
    colors = ListedColormap(["#f5f8f8", "#d7e9e9", "#a7d2cc", "#548e89", "#205e5a"])
    fig, ax = plt.subplots(figsize=(7.4, 3.0))
    ax.imshow(data, cmap=colors, vmin=0, vmax=4, aspect="auto", interpolation="nearest")
    for row, values in enumerate(data):
        for col, value in enumerate(values):
            ax.text(col, row, str(value), ha="center", va="center", fontsize=13,
                    color="white" if value >= 3 else "#163332",
                    fontweight="bold" if row == 2 else "normal")
    ax.set_yticks(range(4), labels)
    ax.set_xticks(range(len(target)), [str(t) for t in range(len(target))])
    ax.set_xlabel("Time slot", labelpad=6)
    ax.set_title("Two deliverable profiles average to an impossible promise", loc="left", fontsize=13, pad=12)
    ax.tick_params(length=0, pad=6)
    ax.set_xticks(np.arange(len(target) - 1) + 0.5, minor=True)
    ax.set_yticks(np.arange(3) + 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=1.6)
    ax.tick_params(which="minor", length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "figure.png", dpi=180, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
