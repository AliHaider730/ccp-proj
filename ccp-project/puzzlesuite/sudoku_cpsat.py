"""Independent exploration #1: Google OR-Tools CP-SAT as an off-the-shelf CSP solver.

Used only as a comparison point and cross-check; the hand-written solvers in
``sudoku_csp.py`` are the core of the project. OR-Tools is optional: the suite
works without it (``available()`` returns False).
"""
from __future__ import annotations

import time

from .sudoku import ALL_UNITS, CELLS, SolveResult, parse, validate

NAME = "cpsat"

try:  # pragma: no cover - import guard
    from ortools.sat.python import cp_model

    _OK = True
except Exception:  # pragma: no cover
    _OK = False


def available() -> bool:
    return _OK


def solve(puzzle: str | list[int], time_limit_s: float = 30.0) -> SolveResult:
    if not _OK:
        raise RuntimeError("ortools is not installed (pip install ortools)")
    grid = parse(puzzle) if isinstance(puzzle, str) else list(puzzle)
    validate(grid)
    start = time.perf_counter()
    model = cp_model.CpModel()
    x = [model.NewIntVar(1, 9, f"c{i}") for i in range(CELLS)]
    for unit in ALL_UNITS:
        model.AddAllDifferent([x[c] for c in unit])
    for i, v in enumerate(grid):
        if v:
            model.Add(x[i] == v)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit_s
    solver.parameters.num_workers = 1  # single worker => deterministic, comparable
    status = solver.Solve(model)
    ms = (time.perf_counter() - start) * 1000
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        sol = [solver.Value(v) for v in x]
        return SolveResult(NAME, True, sol, int(solver.NumBranches()), int(solver.NumConflicts()), ms, "solved")
    st = "unsolvable" if status == cp_model.INFEASIBLE else "limit"
    return SolveResult(NAME, False, None, int(solver.NumBranches()), int(solver.NumConflicts()), ms, st)
