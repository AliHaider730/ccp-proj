"""Sudoku as a Constraint Satisfaction Problem.

Variables : 81 cells.            Domains : subsets of {1..9} stored as bitmasks.
Constraints: 27 all-different units (9 rows, 9 columns, 9 boxes), i.e. binary != between peers.

The solver is configurable so each technique can be switched on independently
(ablation study in the benchmark):

* ``mrv``        - Minimum Remaining Values variable ordering, degree heuristic as tie-break.
* ``ac3``        - AC-3 arc consistency run once on the givens before search.
* ``propagate``  - constraint propagation inside search: naked singles + hidden singles
                   (the "assign / eliminate" scheme popularised by Peter Norvig).

Forward checking (remove the assigned digit from all peers; fail on an empty domain)
is always on for every CSP variant.
"""
from __future__ import annotations

import random
import time
from collections import deque

from .sudoku import (
    ALL,
    CELLS,
    PEERS,
    UNITS_OF,
    SolveResult,
    digits_of,
    is_solved,
    parse,
    popcount,
    validate,
)


class CSPSolver:
    def __init__(self, name: str, mrv: bool = False, ac3: bool = False, propagate: bool = False,
                 node_limit: int = 2_000_000, time_limit_s: float = 30.0, rng: random.Random | None = None):
        self.name = name
        self.mrv = mrv
        self.ac3 = ac3
        self.propagate = propagate
        self.node_limit = node_limit
        self.time_limit_s = time_limit_s
        self.rng = rng  # if set, value order is shuffled (used by the generator)
        self.nodes = 0
        self.backtracks = 0
        self._start = 0.0
        self._limit_hit = False
        self.arc_revisions = 0

    # ---------------------------------------------------------------- propagation
    def _eliminate(self, dom: list[int], cell: int, d: int) -> bool:
        bit = 1 << d
        if not dom[cell] & bit:
            return True
        dom[cell] &= ~bit
        if dom[cell] == 0:
            return False
        if self.propagate:
            # naked single: cell has one digit left -> remove it from all peers
            if popcount(dom[cell]) == 1:
                v = digits_of(dom[cell])[0]
                for p in PEERS[cell]:
                    if not self._eliminate(dom, p, v):
                        return False
            # hidden single: a unit with a single place left for digit d
            for unit in UNITS_OF[cell]:
                places = [s for s in unit if dom[s] & bit]
                if not places:
                    return False
                if len(places) == 1 and popcount(dom[places[0]]) > 1:
                    if not self._assign(dom, places[0], d):
                        return False
        return True

    def _assign(self, dom: list[int], cell: int, v: int) -> bool:
        """Fix cell := v by eliminating every other digit, then forward-check peers."""
        for d in digits_of(dom[cell] & ~(1 << v)):
            if not self._eliminate(dom, cell, d):
                return False
        if not dom[cell] & (1 << v):
            return False
        for p in PEERS[cell]:
            if not self._eliminate(dom, p, v):
                return False
        return True

    def _ac3(self, dom: list[int]) -> bool:
        """Classic AC-3 on the binary != constraints between peers."""
        queue = deque((a, b) for a in range(CELLS) for b in PEERS[a])
        while queue:
            xi, xj = queue.popleft()
            self.arc_revisions += 1
            # revise(xi, xj): remove v from D(xi) if D(xj) == {v}
            if popcount(dom[xj]) == 1 and dom[xi] & dom[xj]:
                dom[xi] &= ~dom[xj]
                if dom[xi] == 0:
                    return False
                for xk in PEERS[xi]:
                    if xk != xj:
                        queue.append((xk, xi))
        return True

    # ---------------------------------------------------------------- search
    def _select(self, dom: list[int]) -> int | None:
        # A cell is "unassigned" if it still has several digits, or has a single digit
        # that has not yet been forward-checked out of its peers' domains.
        unassigned = [
            c for c in range(CELLS)
            if popcount(dom[c]) > 1 or any(dom[p] & dom[c] for p in PEERS[c])
        ]
        if not unassigned:
            return None
        if not self.mrv:
            return unassigned[0]
        return min(
            unassigned,
            key=lambda c: (popcount(dom[c]), -sum(1 for p in PEERS[c] if popcount(dom[p]) > 1), c),
        )

    def _search(self, dom: list[int]) -> list[int] | None:
        cell = self._select(dom)
        if cell is None:
            return dom
        values = digits_of(dom[cell])
        if self.rng:
            self.rng.shuffle(values)
        for v in values:
            self.nodes += 1
            if self.nodes >= self.node_limit or (
                self.nodes % 512 == 0 and time.perf_counter() - self._start > self.time_limit_s
            ):
                self._limit_hit = True
                return None
            new = dom[:]
            if self._assign(new, cell, v):
                result = self._search(new)
                if result is not None:
                    return result
                if self._limit_hit:
                    return None
            self.backtracks += 1
        return None

    def _initial_domains(self, grid: list[int]) -> list[int] | None:
        dom = [ALL] * CELLS
        for cell, v in enumerate(grid):
            if v and not self._assign(dom, cell, v):
                return None
        return dom

    def solve(self, puzzle: str | list[int]) -> SolveResult:
        grid = parse(puzzle) if isinstance(puzzle, str) else list(puzzle)
        validate(grid)
        self.nodes = self.backtracks = self.arc_revisions = 0
        self._limit_hit = False
        self._start = time.perf_counter()
        dom = self._initial_domains(grid)
        if dom is not None and self.ac3 and not self._ac3(dom):
            dom = None
        final = self._search(dom) if dom is not None else None
        ms = (time.perf_counter() - self._start) * 1000
        if final is not None:
            sol = [digits_of(m)[0] for m in final]
            if not is_solved(sol):  # defensive self-check: never report an invalid grid as solved
                raise RuntimeError(f"{self.name} produced an invalid grid")
            return SolveResult(self.name, True, sol, self.nodes, self.backtracks, ms, "solved")
        status = "limit" if self._limit_hit else "unsolvable"
        return SolveResult(self.name, False, None, self.nodes, self.backtracks, ms, status)

    def count_solutions(self, puzzle: str | list[int], limit: int = 2) -> int:
        """Count solutions up to ``limit`` (used to verify uniqueness)."""
        grid = parse(puzzle) if isinstance(puzzle, str) else list(puzzle)
        validate(grid)
        dom = self._initial_domains(grid)
        if dom is None:
            return 0
        count = 0

        def rec(d: list[int]) -> None:
            nonlocal count
            if count >= limit:
                return
            cell = self._select(d)
            if cell is None:
                count += 1
                return
            for v in digits_of(d[cell]):
                new = d[:]
                if self._assign(new, cell, v):
                    rec(new)
                    if count >= limit:
                        return

        rec(dom)
        return count


def make(name: str, **kw) -> CSPSolver:
    return CSPSolver(name, **kw)


VARIANTS = {
    "csp-fc": dict(mrv=False, ac3=False, propagate=False),
    "csp-mrv-fc": dict(mrv=True, ac3=False, propagate=False),
    "csp-ac3-mrv-fc": dict(mrv=True, ac3=True, propagate=False),
    "csp-propagation": dict(mrv=True, ac3=True, propagate=True),
}


def solve(puzzle: str | list[int], variant: str = "csp-propagation", **kw) -> SolveResult:
    return CSPSolver(variant, **VARIANTS[variant], **kw).solve(puzzle)
