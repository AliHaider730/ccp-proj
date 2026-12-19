"""Command line interface:  python -m puzzlesuite <command> ..."""
from __future__ import annotations

import argparse
import sys

from . import eight_puzzle, sudoku_cpsat, sudoku_csp, sudoku_naive
from .agent import HintAgent
from .sudoku import InvalidPuzzle, SolveResult, parse, pretty, name
from .sudoku_logic import diagnose, solve_logically

SOLVERS = ["naive", *sudoku_csp.VARIANTS, "cpsat"]
DEMO_PUZZLE = "003020600900305001001806400008102900700000008006708200002609500800203009005010300"  # easy
HARD_PUZZLE = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"  # hard (Inkala, 2012)


def _solve(grid: list[int], solver: str) -> SolveResult:
    if solver == "naive":
        return sudoku_naive.solve(grid)
    if solver == "cpsat":
        return sudoku_cpsat.solve(grid)
    return sudoku_csp.solve(grid, solver)


def _load(text: str) -> list[int]:
    return parse(text)


def cmd_solve(a: argparse.Namespace) -> int:
    grid = _load(a.puzzle)
    print("Puzzle:\n" + pretty(grid) + "\n")
    r = _solve(grid, a.solver)
    if r.solved:
        print(f"Solved with {r.solver}: {r.nodes} nodes, {r.backtracks} backtracks, {r.time_ms:.1f} ms\n")
        print(pretty(r.grid))
        return 0
    print(f"No solution found ({r.status}) after {r.nodes} nodes.")
    return 2


def cmd_hint(a: argparse.Namespace) -> int:
    grid = _load(a.puzzle)
    h = HintAgent().act(grid)
    print(f"[{h.rule}] {h.explanation}")
    if h.kind == "eliminate":
        print("Eliminate: " + ", ".join(f"{d} from {name(c)}" for c, d in h.eliminations[:8]))
    return 0


def cmd_walkthrough(a: argparse.Namespace) -> int:
    grid = _load(a.puzzle)
    final, hints = HintAgent().play(grid)
    for i, h in enumerate(hints, 1):
        print(f"{i:3}. [{h.rule}] {h.explanation}")
    print("\n" + pretty(final))
    return 0


def cmd_grade(a: argparse.Namespace) -> int:
    grid = _load(a.puzzle)
    problems = diagnose(grid)
    if problems:
        print("Inconsistent puzzle: " + problems[0])
        return 2
    res = solve_logically(grid)
    print(f"Logic grade: {res.grade} (solved by rules alone: {res.solved}, steps: {len(res.steps)})")
    return 0


def cmd_generate(a: argparse.Namespace) -> int:
    from .sudoku_generator import generate

    puzzle, solution = generate(a.clues, a.seed)
    print(puzzle)
    if a.show_solution:
        print(solution)
    return 0


def cmd_eight(a: argparse.Namespace) -> int:
    start = eight_puzzle.parse(a.state) if a.state else eight_puzzle.scramble(a.depth, a.seed)
    print("Start state:\n" + eight_puzzle.pretty(start) + "\n")
    strategies = eight_puzzle.STRATEGIES if a.strategy == "all" else [a.strategy]
    for s in strategies:
        r = eight_puzzle.solve(start, s)
        print(f"{s:18} cost={r.cost:2}  expanded={r.expanded:6}  generated={r.generated:6}  {r.time_ms:8.1f} ms")
    return 0


def cmd_benchmark(a: argparse.Namespace) -> int:
    from .benchmark import run_all

    run_all(a.stage)
    return 0


def cmd_demo(a: argparse.Namespace) -> int:
    print("=== 1. Solve a hard Sudoku with every solver ===")
    grid = _load(HARD_PUZZLE)
    print(pretty(grid) + "\n")
    for s in SOLVERS:
        if s == "cpsat" and not sudoku_cpsat.available():
            continue
        r = _solve(grid, s)
        print(f"{s:16} solved={r.solved}  nodes={r.nodes:6}  {r.time_ms:7.1f} ms")
    print("\n=== 2. Explainable hint from the agent ===")
    print(HintAgent().act(_load(DEMO_PUZZLE)).explanation)
    print("\n=== 3. Edge case: puzzle that looks fine but has no solution ===")
    bad = "123456780" + "000000009" + "0" * 63
    print("diagnosis:", diagnose(parse(bad)) or "no immediate conflict")
    r = sudoku_csp.solve(bad)
    print(f"solver result: {r.status}")
    print("\n=== 4. 8-puzzle: BFS vs A* ===")
    start = eight_puzzle.scramble(30, 1)
    print(eight_puzzle.pretty(start))
    for s in ("bfs", "astar-manhattan"):
        r = eight_puzzle.solve(start, s)
        print(f"{s:16} cost={r.cost}  expanded={r.expanded}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="puzzlesuite", description="Puzzle Solver Suite (CSP, search, logic)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("solve", help="solve a Sudoku (81 chars, 0 or . = empty)")
    s.add_argument("puzzle")
    s.add_argument("--solver", choices=SOLVERS, default="csp-propagation")
    s.set_defaults(fn=cmd_solve)

    s = sub.add_parser("hint", help="one explained hint for a partially filled grid")
    s.add_argument("puzzle")
    s.set_defaults(fn=cmd_hint)

    s = sub.add_parser("walkthrough", help="step-by-step explained solution")
    s.add_argument("puzzle")
    s.set_defaults(fn=cmd_walkthrough)

    s = sub.add_parser("grade", help="difficulty grade by logic rules")
    s.add_argument("puzzle")
    s.set_defaults(fn=cmd_grade)

    s = sub.add_parser("generate", help="generate a unique-solution puzzle")
    s.add_argument("--clues", type=int, default=30)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--show-solution", action="store_true")
    s.set_defaults(fn=cmd_generate)

    s = sub.add_parser("eight", help="solve an 8-puzzle with search strategies")
    s.add_argument("--state", help="9 digits, 0 = blank, e.g. 283164705")
    s.add_argument("--depth", type=int, default=25, help="random scramble depth if no state is given")
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--strategy", choices=[*eight_puzzle.STRATEGIES, "all"], default="all")
    s.set_defaults(fn=cmd_eight)

    s = sub.add_parser("benchmark", help="run all baseline comparisons and write results/")
    s.add_argument("--stage", choices=["all", "sudoku", "eight", "agent", "report"], default="all")
    s.set_defaults(fn=cmd_benchmark)

    s = sub.add_parser("demo", help="short end-to-end demonstration")
    s.set_defaults(fn=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (InvalidPuzzle, eight_puzzle.UnsolvableError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
