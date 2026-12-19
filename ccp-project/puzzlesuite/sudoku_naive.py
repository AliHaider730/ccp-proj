"""Baseline: naive chronological backtracking.

Static row-major variable order, digits tried 1..9, consistency checked only at
assignment time (no pruning, no heuristics). This is the baseline every other
solver is compared against.
"""
from __future__ import annotations

import time

from .sudoku import CELLS, PEERS, SolveResult, parse, validate

NAME = "naive"


def solve(puzzle: str | list[int], node_limit: int = 1_000_000, time_limit_s: float = 20.0) -> SolveResult:
    grid = parse(puzzle) if isinstance(puzzle, str) else list(puzzle)
    validate(grid)
    start = time.perf_counter()
    nodes = 0
    backtracks = 0
    empties = [c for c in range(CELLS) if grid[c] == 0]
    hit_limit = False

    def ok(cell: int, v: int) -> bool:
        return all(grid[p] != v for p in PEERS[cell])

    def rec(i: int) -> bool:
        nonlocal nodes, backtracks, hit_limit
        if i == len(empties):
            return True
        cell = empties[i]
        for v in range(1, 10):
            if ok(cell, v):
                nodes += 1
                if nodes >= node_limit or (nodes % 2048 == 0 and time.perf_counter() - start > time_limit_s):
                    hit_limit = True
                    return False
                grid[cell] = v
                if rec(i + 1):
                    return True
                if hit_limit:
                    return False
                grid[cell] = 0
                backtracks += 1
        return False

    solved = rec(0)
    ms = (time.perf_counter() - start) * 1000
    status = "solved" if solved else ("limit" if hit_limit else "unsolvable")
    return SolveResult(NAME, solved, grid if solved else None, nodes, backtracks, ms, status)
