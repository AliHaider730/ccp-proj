"""Regenerate data/sudoku_benchmark.csv (deterministic: fixed seeds)."""
import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from puzzlesuite import sudoku_csp
from puzzlesuite.sudoku import parse, to_string
from puzzlesuite.sudoku_generator import generate
from puzzlesuite.sudoku_logic import solve_logically

NAMED = {
    # puzzles taken from public Sudoku collections; validity and uniqueness are verified below
    "inkala-2012": "800000000003600000070090200050007000000045700000100030001000068008500010090000400",
    "known-17clue-a": "4.....8.5.3..........7......2.....6.....8.4......1.......6.3.7.5..2.....1.4......",
    "known-17clue-b": "000000010400000000020000000000050407008000300001090000300400200050100000000806000",
}
TARGETS = [36, 32, 28, 25, 23, 22]
SEEDS_PER_TARGET = 4


def main() -> None:
    rows = []
    for clues in TARGETS:
        for k in range(SEEDS_PER_TARGET):
            seed = clues * 100 + k
            puzzle, solution = generate(clues, seed)
            rows.append((f"gen-{clues}c-s{seed}", puzzle, solution))
    counter = sudoku_csp.CSPSolver("c", mrv=True, propagate=True)
    for name, text in NAMED.items():
        grid = parse(text)
        if counter.count_solutions(grid, 2) != 1:
            print("skipping non-unique/invalid named puzzle", name)
            continue
        res = sudoku_csp.solve(grid)
        rows.append((name, to_string(grid).replace(".", "0"), to_string(res.grid)))
    out = pathlib.Path(__file__).resolve().parents[1] / "data" / "sudoku_benchmark.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "clues", "logic_grade", "puzzle", "solution"])
        for name, puzzle, solution in rows:
            grid = parse(puzzle)
            clues = sum(1 for v in grid if v)
            w.writerow([name, clues, solve_logically(grid).grade, puzzle, solution])
    print(f"wrote {len(rows)} puzzles to {out}")


if __name__ == "__main__":
    main()
