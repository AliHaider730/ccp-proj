"""Benchmarks and baseline comparisons (all numbers in results/ come from here)."""
from __future__ import annotations

import csv
import statistics as st
from collections import Counter
from pathlib import Path

from . import eight_puzzle, sudoku_cpsat, sudoku_csp, sudoku_naive
from .agent import HintAgent
from .sudoku import is_solved, parse

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "sudoku_benchmark.csv"
RESULTS = ROOT / "results"

SUDOKU_SOLVERS = ["naive", "csp-fc", "csp-mrv-fc", "csp-ac3-mrv-fc", "csp-propagation", "cpsat"]
EIGHT_DEPTHS = {"easy (walk 10)": 10, "medium (walk 20)": 20, "hard (walk 40)": 40}
EIGHT_PER_LEVEL = 10


NAIVE_NODE_LIMIT = 300_000
NAIVE_TIME_LIMIT_S = 5.0
CSP_TIME_LIMIT_S = 10.0


def _once(solver: str, grid: list[int]):
    if solver == "naive":
        return sudoku_naive.solve(grid, NAIVE_NODE_LIMIT, NAIVE_TIME_LIMIT_S)
    if solver == "cpsat":
        return sudoku_cpsat.solve(grid)
    return sudoku_csp.solve(grid, solver, time_limit_s=CSP_TIME_LIMIT_S)


def _run(solver: str, grid: list[int], repeats: int):
    """Best-of-N timing; slow runs (>300 ms) are not repeated (node counts are deterministic)."""
    best = _once(solver, grid)
    for _ in range(repeats - 1):
        if best.time_ms > 300:
            break
        r = _once(solver, grid)
        if r.time_ms < best.time_ms:
            best = r
    return best


def run_sudoku(repeats: int = 3) -> list[dict]:
    rows = []
    solvers = [s for s in SUDOKU_SOLVERS if s != "cpsat" or sudoku_cpsat.available()]
    with DATA.open() as f:
        puzzles = list(csv.DictReader(f))
    for p in puzzles:
        grid = parse(p["puzzle"])
        truth = parse(p["solution"])
        for solver in solvers:
            r = _run(solver, grid, repeats)
            rows.append({
                "puzzle": p["name"], "clues": int(p["clues"]), "grade": p["logic_grade"],
                "solver": solver, "solved": r.solved, "status": r.status,
                "correct": bool(r.solved and r.grid == truth and is_solved(r.grid)),
                "nodes": r.nodes, "backtracks": r.backtracks, "time_ms": round(r.time_ms, 3),
            })
    return rows


def run_eight_puzzle() -> list[dict]:
    rows = []
    for level, depth in EIGHT_DEPTHS.items():
        for k in range(EIGHT_PER_LEVEL):
            start = eight_puzzle.scramble(depth, seed=depth * 100 + k)
            optimal = eight_puzzle.solve(start, "bfs").cost
            for strat in eight_puzzle.STRATEGIES:
                r = eight_puzzle.solve(start, strat)
                rows.append({
                    "level": level, "instance": k, "solver": strat, "cost": r.cost,
                    "optimal_cost": optimal, "is_optimal": r.cost == optimal,
                    "expanded": r.expanded, "generated": r.generated,
                    "max_frontier": r.max_frontier, "time_ms": round(r.time_ms, 3),
                })
    return rows


def run_hint_agent() -> list[dict]:
    """Soundness + effectiveness of the logic/agent layer on every benchmark puzzle."""
    rows = []
    with DATA.open() as f:
        puzzles = list(csv.DictReader(f))
    for p in puzzles:
        grid = parse(p["puzzle"])
        truth = parse(p["solution"])
        final, hints = HintAgent().play(grid)
        placements = [h for h in hints if h.kind == "place"]
        wrong = [h for h in placements if truth[h.cell] != h.digit]
        by_rule = Counter(h.rule for h in hints)
        rows.append({
            "puzzle": p["name"], "grade": p["logic_grade"], "solved": final == truth,
            "steps": len(hints), "wrong_hints": len(wrong),
            "lookahead_steps": by_rule.get("csp look-ahead", 0),
            "rules_used": "; ".join(f"{k}={v}" for k, v in sorted(by_rule.items())),
        })
    return rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _md_table(header: list[str], body: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in body]
    return "\n".join(out)


def summarize_sudoku(rows: list[dict]) -> str:
    solvers = list(dict.fromkeys(r["solver"] for r in rows))
    base_nodes = {r["puzzle"]: r["nodes"] for r in rows if r["solver"] == "naive"}
    body = []
    for s in solvers:
        rs = [r for r in rows if r["solver"] == s]
        solved = [r for r in rs if r["solved"]]
        correct = sum(r["correct"] for r in rs)
        body.append([
            s, f"{len(solved)}/{len(rs)}", f"{correct}/{len(rs)}",
            f"{statistics_median([r['nodes'] for r in rs]):.0f}",
            f"{st.mean(r['nodes'] for r in rs):.0f}",
            f"{statistics_median([r['time_ms'] for r in rs]):.2f}",
            f"{max(r['time_ms'] for r in rs):.1f}",
        ])
    t1 = _md_table(["solver", "solved", "correct", "median nodes", "mean nodes", "median ms", "max ms"], body)

    grades = ["easy", "medium", "hard"]
    body2 = []
    for s in solvers:
        row = [s]
        for g in grades:
            vals = [r["nodes"] for r in rows if r["solver"] == s and r["grade"] == g]
            row.append(f"{statistics_median(vals):.0f}" if vals else "-")
        body2.append(row)
    n_by_grade = {g: len({r['puzzle'] for r in rows if r['grade'] == g}) for g in grades}
    t2 = _md_table(["solver"] + [f"{g} (n={n_by_grade[g]}) median nodes" for g in grades], body2)

    # reduction vs naive on the hardest puzzles (by naive node count)
    hardest = sorted(base_nodes, key=base_nodes.get, reverse=True)[:5]
    body3 = []
    for pz in hardest:
        row = [pz, base_nodes[pz]]
        for s in solvers[1:]:
            n = next(r["nodes"] for r in rows if r["puzzle"] == pz and r["solver"] == s)
            row.append(n)
        body3.append(row)
    t3 = _md_table(["puzzle (5 hardest for naive)", "naive"] + solvers[1:], body3)
    return (
        "### Sudoku: all solvers (27 puzzles)\n\n" + t1 +
        "\n\n### Sudoku: median search nodes by logic grade\n\n" + t2 +
        "\n\n### Sudoku: nodes on the five puzzles that were hardest for the naive baseline\n\n" + t3 + "\n"
    )


def statistics_median(values: list[float]) -> float:
    return st.median(values) if values else 0.0


def summarize_eight(rows: list[dict]) -> str:
    solvers = eight_puzzle.STRATEGIES
    levels = list(EIGHT_DEPTHS)
    body = []
    for lv in levels:
        for s in solvers:
            rs = [r for r in rows if r["level"] == lv and r["solver"] == s]
            body.append([
                lv, s, f"{st.mean(r['cost'] for r in rs):.1f}",
                f"{sum(r['is_optimal'] for r in rs)}/{len(rs)}",
                f"{st.mean(r['expanded'] for r in rs):.0f}",
                f"{st.mean(r['max_frontier'] for r in rs):.0f}",
                f"{st.mean(r['time_ms'] for r in rs):.2f}",
            ])
    return "### 8-puzzle: search strategies (10 instances per level)\n\n" + _md_table(
        ["level", "strategy", "mean cost", "optimal", "mean expanded", "mean max frontier", "mean ms"], body) + "\n"


def summarize_agent(rows: list[dict]) -> str:
    total_steps = sum(r["steps"] for r in rows)
    body = [
        ["puzzles solved by the hint agent", f"{sum(r['solved'] for r in rows)}/{len(rows)}"],
        ["total hints produced", total_steps],
        ["hints that contradicted the true solution", sum(r["wrong_hints"] for r in rows)],
        ["puzzles needing CSP look-ahead (logic alone insufficient)",
         f"{sum(1 for r in rows if r['lookahead_steps'])}/{len(rows)}"],
    ]
    return "### Logic rules + hint agent (soundness check)\n\n" + _md_table(["metric", "value"], body) + "\n"


def plots(sudoku_rows: list[dict], eight_rows: list[dict]) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    solvers = list(dict.fromkeys(r["solver"] for r in sudoku_rows))
    med_nodes = [max(statistics_median([r["nodes"] for r in sudoku_rows if r["solver"] == s]), 0.5) for s in solvers]
    mean_time = [st.mean(r["time_ms"] for r in sudoku_rows if r["solver"] == s) for s in solvers]
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    ax[0].bar(solvers, med_nodes, color="#0f766e")
    ax[0].set_yscale("log")
    ax[0].set_title("Sudoku: median search nodes (log scale)")
    ax[1].bar(solvers, mean_time, color="#1e1b4b")
    ax[1].set_title("Sudoku: mean solve time (ms)")
    for a in ax:
        a.tick_params(axis="x", rotation=30)
    fig.tight_layout()
    fig.savefig(RESULTS / "sudoku_comparison.png", dpi=140)
    plt.close(fig)

    levels = list(EIGHT_DEPTHS)
    fig, ax = plt.subplots(figsize=(8, 4))
    width = 0.15
    for i, s in enumerate(eight_puzzle.STRATEGIES):
        vals = [st.mean(r["expanded"] for r in eight_rows if r["level"] == lv and r["solver"] == s) for lv in levels]
        ax.bar([x + i * width for x in range(len(levels))], vals, width, label=s)
    ax.set_xticks([x + 2 * width for x in range(len(levels))])
    ax.set_xticklabels(levels)
    ax.set_yscale("log")
    ax.set_title("8-puzzle: mean nodes expanded (log scale)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(RESULTS / "eight_puzzle_expanded.png", dpi=140)
    plt.close(fig)


def _read_csv(path: Path) -> list[dict]:
    def conv(v: str):
        if v in ("True", "False"):
            return v == "True"
        for t in (int, float):
            try:
                return t(v)
            except ValueError:
                pass
        return v

    with path.open() as f:
        return [{k: conv(v) for k, v in row.items()} for row in csv.DictReader(f)]


def run_all(stage: str = "all") -> None:
    """Stages exist so a slow machine can run them one at a time: sudoku, eight, agent, report."""
    RESULTS.mkdir(exist_ok=True)
    if stage in ("all", "sudoku"):
        _write_csv(RESULTS / "sudoku_benchmark_results.csv", run_sudoku())
    if stage in ("all", "eight"):
        _write_csv(RESULTS / "eight_puzzle_results.csv", run_eight_puzzle())
    if stage in ("all", "agent"):
        _write_csv(RESULTS / "hint_agent_results.csv", run_hint_agent())
    if stage in ("all", "report"):
        s_rows = _read_csv(RESULTS / "sudoku_benchmark_results.csv")
        e_rows = _read_csv(RESULTS / "eight_puzzle_results.csv")
        a_rows = _read_csv(RESULTS / "hint_agent_results.csv")
        plots(s_rows, e_rows)
        summary = (
            "# Benchmark summary\n\nGenerated by `python -m puzzlesuite benchmark`. "
            "Node counts are deterministic; times are the best of up to 3 runs (slow runs are timed once) "
            "on the machine that ran the benchmark. "
            "Search limits: naive baseline 300,000 nodes or 5 s; CSP variants 10 s. "
            "Runs that hit a limit count as unsolved.\n\n"
            + summarize_sudoku(s_rows) + "\n" + summarize_eight(e_rows) + "\n" + summarize_agent(a_rows)
        )
        (RESULTS / "summary.md").write_text(summary)
        print(summary)
