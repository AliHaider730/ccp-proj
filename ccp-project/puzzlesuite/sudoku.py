"""Sudoku model: parsing, formatting, peers/units and validity checks.

A puzzle is an 81-character string, row-major. '0' or '.' means empty.
Candidate sets are stored as 9-bit-style masks: bit d (1..9) set => digit d possible.
"""
from __future__ import annotations

from dataclasses import dataclass

N = 9
CELLS = 81
ALL = sum(1 << d for d in range(1, 10))  # 0b1111111110


class InvalidPuzzle(ValueError):
    """Raised when a puzzle string is malformed or violates a Sudoku rule."""


def _build_units() -> tuple[list[list[int]], list[list[list[int]]], list[set[int]]]:
    rows = [[r * 9 + c for c in range(9)] for r in range(9)]
    cols = [[r * 9 + c for r in range(9)] for c in range(9)]
    boxes = [
        [(br * 3 + r) * 9 + (bc * 3 + c) for r in range(3) for c in range(3)]
        for br in range(3)
        for bc in range(3)
    ]
    all_units = rows + cols + boxes
    units_of = [[u for u in all_units if cell in u] for cell in range(CELLS)]
    peers = [set(sum(units_of[cell], [])) - {cell} for cell in range(CELLS)]
    return all_units, units_of, peers


ALL_UNITS, UNITS_OF, PEERS = _build_units()
ROW_UNITS = ALL_UNITS[:9]
COL_UNITS = ALL_UNITS[9:18]
BOX_UNITS = ALL_UNITS[18:]


def popcount(mask: int) -> int:
    return bin(mask).count("1")


def digits_of(mask: int) -> list[int]:
    return [d for d in range(1, 10) if mask & (1 << d)]


def parse(puzzle: str) -> list[int]:
    """Parse an 81-char string into a list of ints (0 = empty). Raises InvalidPuzzle."""
    s = "".join(ch for ch in puzzle if not ch.isspace() and ch != "|" and ch not in "-+")
    if len(s) != CELLS:
        raise InvalidPuzzle(f"Expected 81 cells, got {len(s)}.")
    grid = []
    for i, ch in enumerate(s):
        if ch in "0.":
            grid.append(0)
        elif ch in "123456789":
            grid.append(int(ch))
        else:
            raise InvalidPuzzle(f"Illegal character {ch!r} at position {i}.")
    return grid


def to_string(grid: list[int]) -> str:
    return "".join(str(v) if v else "." for v in grid)


def conflicts(grid: list[int]) -> list[tuple[int, int, int]]:
    """Return (cell_a, cell_b, digit) for every pair of peers holding the same digit."""
    found = []
    for a in range(CELLS):
        if not grid[a]:
            continue
        for b in PEERS[a]:
            if b > a and grid[b] == grid[a]:
                found.append((a, b, grid[a]))
    return found


def name(cell: int) -> str:
    return f"R{cell // 9 + 1}C{cell % 9 + 1}"


def validate(grid: list[int]) -> None:
    """Raise InvalidPuzzle with a human-readable explanation if the givens clash."""
    bad = conflicts(grid)
    if bad:
        a, b, d = bad[0]
        raise InvalidPuzzle(f"Digit {d} appears twice among peers: {name(a)} and {name(b)}.")


def is_solved(grid: list[int]) -> bool:
    if any(v == 0 for v in grid):
        return False
    return all(sorted(grid[c] for c in unit) == list(range(1, 10)) for unit in ALL_UNITS)


def pretty(grid: list[int]) -> str:
    lines = []
    for r in range(9):
        if r in (3, 6):
            lines.append("------+-------+------")
        row = []
        for c in range(9):
            if c in (3, 6):
                row.append("|")
            v = grid[r * 9 + c]
            row.append(str(v) if v else ".")
        lines.append(" ".join(row))
    return "\n".join(lines)


def candidates(grid: list[int]) -> list[int]:
    """Candidate masks from the givens alone (solved cells get a single-bit mask)."""
    cands = []
    for cell in range(CELLS):
        if grid[cell]:
            cands.append(1 << grid[cell])
        else:
            used = 0
            for p in PEERS[cell]:
                if grid[p]:
                    used |= 1 << grid[p]
            cands.append(ALL & ~used)
    return cands


@dataclass
class SolveResult:
    """Uniform result object returned by every Sudoku solver."""

    solver: str
    solved: bool
    grid: list[int] | None
    nodes: int  # search decisions (value assignments tried); CP-SAT reports branches
    backtracks: int
    time_ms: float
    status: str = "solved"  # solved | unsolvable | limit
