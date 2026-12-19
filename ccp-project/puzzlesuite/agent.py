"""The Hint Agent: a goal-based agent described with PEAS.

Performance : hints are (1) correct, (2) as simple as possible, (3) explained.
Environment : a partially filled 9x9 Sudoku grid (fully observable, deterministic,
              static, discrete, single agent, sequential).
Actuators   : emits a Hint (place a digit / eliminate candidates / report inconsistency).
Sensors     : the current grid (percept).

Decision procedure (simplest sufficient reasoning first):
    1. consistency check (logic)         -> report contradictions
    2. human logic rules, easiest first  -> explainable hint
    3. CSP look-ahead (search)           -> reveal a forced digit, flagged as search-derived
"""
from __future__ import annotations

from . import sudoku_csp
from .sudoku import CELLS, SolveResult, is_solved, name, popcount
from .sudoku_logic import Hint, State, apply, diagnose, next_logical_step


class HintAgent:
    def __init__(self) -> None:
        self.last_lookahead: SolveResult | None = None

    def act(self, grid: list[int], state: State | None = None) -> Hint:
        """Choose one hint for ``grid``. Pass ``state`` to keep eliminations between calls."""
        if is_solved(grid):
            return Hint("done", "done", "The puzzle is already solved.")
        problems = diagnose(grid)
        if problems:
            return Hint("inconsistency check", "inconsistent", problems[0])
        state = state or State.from_grid(grid)
        step = next_logical_step(state)
        if step:
            return step
        # Logic is stuck: fall back to search (CSP) and reveal the most constrained cell.
        res = sudoku_csp.solve(grid, "csp-propagation")
        self.last_lookahead = res
        if not res.solved:
            return Hint(
                "dead-end", "dead-end",
                "No solution exists from this position: one of the digits already entered must be wrong.",
            )
        cell = min((c for c in range(CELLS) if grid[c] == 0), key=lambda c: (popcount(state.cands[c]), c))
        d = res.grid[cell]
        return Hint(
            "csp look-ahead", "place",
            f"No simple logical rule applies. Search shows {name(cell)} must be {d} "
            f"(found after {res.nodes} search decisions).",
            cell, d, rank=4,
        )

    def play(self, grid: list[int], max_steps: int = 500) -> tuple[list[int], list[Hint]]:
        """Run the agent to completion, applying every hint. Returns (final grid, hints)."""
        grid = list(grid)
        state = State.from_grid(grid)
        hints: list[Hint] = []
        for _ in range(max_steps):
            h = self.act(grid, state)
            hints.append(h)
            if h.kind in ("done", "inconsistent", "dead-end"):
                break
            apply(state, h)
            if h.kind == "place":
                grid[h.cell] = h.digit
        return grid, hints
