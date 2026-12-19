"""Draw docs/architecture.png (system architecture and concept mapping)."""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = pathlib.Path(__file__).resolve().parents[1] / "docs" / "architecture.png"
fig, ax = plt.subplots(figsize=(12, 6.4))
ax.set_xlim(0, 12)
ax.set_ylim(0, 6.4)
ax.axis("off")


def box(x, y, w, h, title, sub="", color="#e2e8f0", edge="#1e1b4b"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=color, ec=edge, lw=1.4))
    ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=9.5, weight="bold")
    if sub:
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=7.5)


def arrow(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color="#334155", lw=1.3))


box(0.3, 5.0, 2.6, 1.0, "User / CLI", "python -m puzzlesuite ...", "#fef3c7")
box(4.0, 5.0, 3.2, 1.0, "cli.py", "parse args, route commands", "#fef3c7")
box(8.3, 5.0, 3.4, 1.0, "benchmark.py", "baselines, metrics, plots", "#fef3c7")
box(0.3, 3.1, 3.4, 1.2, "sudoku.py", "model, parse, validate, peers/units", "#dbeafe")
box(4.3, 3.1, 3.5, 1.2, "agent.py  (PEAS HintAgent)", "consistency -> logic -> CSP look-ahead", "#ccfbf1")
box(8.4, 3.1, 3.3, 1.2, "eight_puzzle.py", "BFS, UCS, greedy, A* (2 heuristics)", "#ede9fe")
box(0.3, 1.0, 3.4, 1.3, "sudoku_naive.py", "BASELINE: chronological backtracking", "#fee2e2")
box(4.0, 1.0, 3.4, 1.3, "sudoku_csp.py", "FC, MRV, AC-3, propagation", "#dbeafe")
box(7.7, 1.0, 2.1, 1.3, "sudoku_logic.py", "4 inference rules", "#ccfbf1")
box(10.0, 1.0, 1.8, 1.3, "sudoku_cpsat.py", "OR-Tools cross-check", "#fde68a")
for a, b in [((2.9, 5.5), (4.0, 5.5)), ((7.2, 5.5), (8.3, 5.5)), ((5.6, 5.0), (6.0, 4.3)),
             ((5.6, 3.1), (5.7, 2.3)), ((6.4, 3.1), (8.4, 2.3)), ((9.9, 5.0), (10.0, 4.3)),
             ((2.0, 3.1), (2.0, 2.3)), ((3.7, 3.7), (4.3, 3.7)), ((7.2, 5.2), (8.5, 4.3))]:
    arrow(*a, *b)
ax.text(6, 0.45, "Course topics: Agents/PEAS (agent.py)  |  CSP (sudoku_csp.py)  |  "
        "Uninformed + informed search (eight_puzzle.py)  |  Logic/KR (sudoku_logic.py)",
        ha="center", fontsize=8.5, style="italic")
ax.set_title("Puzzle Solver Suite - architecture and course-concept mapping", fontsize=12, weight="bold")
fig.savefig(OUT, dpi=140, bbox_inches="tight")
