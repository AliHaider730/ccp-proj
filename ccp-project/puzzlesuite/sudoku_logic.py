"""Logic and knowledge representation for Sudoku.

Knowledge base : the candidate set of every cell (what is still *possible*).
Inference rules: human-style deduction rules, each producing an explainable step.
    1. Naked single   - a cell has exactly one candidate left.
    2. Hidden single  - a digit has exactly one possible place inside a unit.
    3. Pointing pair  - in a box a digit is confined to one row/column, so it can be
                        removed from the rest of that row/column.
    4. Naked pair     - two cells in a unit share the same two candidates, so those
                        digits can be removed from the other cells of the unit.

Every rule is *sound* (never removes a true solution digit); the test-suite checks this
against solved grids. The rules are used for (a) explainable hints, (b) difficulty
grading, and (c) consistency checking of user input.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .sudoku import (
    ALL_UNITS,
    BOX_UNITS,
    CELLS,
    COL_UNITS,
    PEERS,
    ROW_UNITS,
    candidates,
    conflicts,
    digits_of,
    name,
    popcount,
)

UNIT_NAMES = (
    [f"row {i + 1}" for i in range(9)]
    + [f"column {i + 1}" for i in range(9)]
    + [f"box {i + 1}" for i in range(9)]
)


@dataclass
class Hint:
    rule: str
    kind: str  # "place" | "eliminate" | "inconsistent" | "dead-end" | "done"
    explanation: str
    cell: int | None = None
    digit: int | None = None
    eliminations: list[tuple[int, int]] = field(default_factory=list)
    rank: int = 0  # difficulty rank of the rule


@dataclass
class State:
    values: list[int]
    cands: list[int]

    @classmethod
    def from_grid(cls, grid: list[int]) -> "State":
        return cls(list(grid), candidates(grid))

    def place(self, cell: int, d: int) -> None:
        self.values[cell] = d
        self.cands[cell] = 1 << d
        for p in PEERS[cell]:
            self.cands[p] &= ~(1 << d)

    def eliminate(self, cell: int, d: int) -> None:
        self.cands[cell] &= ~(1 << d)

    def contradiction(self) -> bool:
        return any(c == 0 for c in self.cands)


# ----------------------------------------------------------------------------- rules
def naked_single(s: State) -> Hint | None:
    for c in range(CELLS):
        if s.values[c] == 0 and popcount(s.cands[c]) == 1:
            d = digits_of(s.cands[c])[0]
            return Hint(
                "naked single", "place",
                f"{name(c)} can only be {d}: every other digit already appears in its row, column or box.",
                c, d, rank=1,
            )
    return None


def hidden_single(s: State) -> Hint | None:
    for ui, unit in enumerate(ALL_UNITS):
        placed = {s.values[c] for c in unit if s.values[c]}
        for d in range(1, 10):
            if d in placed:
                continue
            places = [c for c in unit if s.values[c] == 0 and s.cands[c] & (1 << d)]
            if len(places) == 1:
                c = places[0]
                return Hint(
                    "hidden single", "place",
                    f"In {UNIT_NAMES[ui]}, the digit {d} fits in only one cell, {name(c)}.",
                    c, d, rank=2,
                )
    return None


def pointing_pair(s: State) -> Hint | None:
    for bi, box in enumerate(BOX_UNITS):
        for d in range(1, 10):
            cells = [c for c in box if s.values[c] == 0 and s.cands[c] & (1 << d)]
            if len(cells) < 2:
                continue
            for lines, label in ((ROW_UNITS, "row"), (COL_UNITS, "column")):
                idx = {c // 9 if label == "row" else c % 9 for c in cells}
                if len(idx) != 1:
                    continue
                line = lines[idx.pop()]
                elim = [(c, d) for c in line if c not in box and s.values[c] == 0 and s.cands[c] & (1 << d)]
                if elim:
                    return Hint(
                        "pointing pair", "eliminate",
                        f"In box {bi + 1}, digit {d} can only go in {label} "
                        f"{(cells[0] // 9 if label == 'row' else cells[0] % 9) + 1}, "
                        f"so {d} is removed from the rest of that {label}.",
                        digit=d, eliminations=elim, rank=3,
                    )
    return None


def naked_pair(s: State) -> Hint | None:
    for ui, unit in enumerate(ALL_UNITS):
        pairs: dict[int, list[int]] = {}
        for c in unit:
            if s.values[c] == 0 and popcount(s.cands[c]) == 2:
                pairs.setdefault(s.cands[c], []).append(c)
        for mask, cells in pairs.items():
            if len(cells) != 2:
                continue
            elim = [
                (c, d)
                for c in unit
                if c not in cells and s.values[c] == 0
                for d in digits_of(mask)
                if s.cands[c] & (1 << d)
            ]
            if elim:
                a, b = digits_of(mask)
                return Hint(
                    "naked pair", "eliminate",
                    f"In {UNIT_NAMES[ui]}, {name(cells[0])} and {name(cells[1])} hold only {a}/{b}, "
                    f"so {a} and {b} are removed from the other cells of the unit.",
                    eliminations=elim, rank=3,
                )
    return None


RULES = [naked_single, hidden_single, pointing_pair, naked_pair]


def next_logical_step(s: State) -> Hint | None:
    for rule in RULES:
        h = rule(s)
        if h:
            return h
    return None


def apply(s: State, h: Hint) -> None:
    if h.kind == "place":
        s.place(h.cell, h.digit)
    elif h.kind == "eliminate":
        for c, d in h.eliminations:
            s.eliminate(c, d)


@dataclass
class LogicResult:
    solved: bool
    steps: list[Hint]
    state: State
    grade: str  # easy | medium | hard
    max_rank: int


def solve_logically(grid: list[int]) -> LogicResult:
    """Apply the rules until the puzzle is solved or no rule fires."""
    s = State.from_grid(grid)
    steps: list[Hint] = []
    while not s.contradiction():
        h = next_logical_step(s)
        if h is None:
            break
        apply(s, h)
        steps.append(h)
    solved = all(v for v in s.values) and not s.contradiction()
    max_rank = max((h.rank for h in steps), default=0)
    if solved:
        grade = "easy" if max_rank <= 2 else "medium"
    else:
        grade = "hard"  # needs guessing/search beyond the implemented rules
    return LogicResult(solved, steps, s, grade, max_rank)


def diagnose(grid: list[int]) -> list[str]:
    """Consistency check: explain why a grid is contradictory (empty list = consistent so far)."""
    problems = [f"Digit {d} appears twice: {name(a)} and {name(b)}." for a, b, d in conflicts(grid)]
    if not problems:
        cands = candidates(grid)
        for c in range(CELLS):
            if grid[c] == 0 and cands[c] == 0:
                problems.append(f"{name(c)} has no legal digit left: all of 1-9 appear among its peers.")
    return problems
