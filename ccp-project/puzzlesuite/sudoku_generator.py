"""Puzzle generator: random full grid by randomised CSP search, then remove clues
while the solution stays unique (checked with the CSP solution counter)."""
from __future__ import annotations

import random

from .sudoku import CELLS, to_string
from .sudoku_csp import CSPSolver


def random_solution(rng: random.Random) -> list[int]:
    solver = CSPSolver("gen", mrv=True, propagate=True, rng=rng)
    res = solver.solve([0] * CELLS)
    assert res.solved and res.grid
    return res.grid


def generate(clues: int, seed: int) -> tuple[str, str]:
    """Return (puzzle, solution) strings with a unique solution and about ``clues`` givens."""
    rng = random.Random(seed)
    solution = random_solution(rng)
    puzzle = list(solution)
    counter = CSPSolver("count", mrv=True, propagate=True)
    order = list(range(CELLS))
    rng.shuffle(order)
    remaining = CELLS
    for cell in order:
        if remaining <= clues:
            break
        saved = puzzle[cell]
        puzzle[cell] = 0
        if counter.count_solutions(puzzle, limit=2) == 1:
            remaining -= 1
        else:
            puzzle[cell] = saved
    return to_string(puzzle).replace(".", "0"), to_string(solution)
