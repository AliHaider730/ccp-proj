import csv
from pathlib import Path

import pytest

from puzzlesuite import sudoku_cpsat, sudoku_csp, sudoku_naive
from puzzlesuite.sudoku import is_solved, parse
from puzzlesuite.sudoku_generator import generate

EASY = "003020600900305001001806400008102900700000008006708200002609500800203009005010300"
HARD = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
UNSOLVABLE = "123456780" + "000000009" + "0" * 63
DATA = Path(__file__).resolve().parents[1] / "data" / "sudoku_benchmark.csv"


def givens_preserved(puzzle, solution):
    return all(p == 0 or p == s for p, s in zip(parse(puzzle), solution))


@pytest.mark.parametrize("variant", list(sudoku_csp.VARIANTS))
@pytest.mark.parametrize("puzzle", [EASY, HARD])
def test_every_csp_variant_returns_a_valid_solution(variant, puzzle):
    r = sudoku_csp.solve(puzzle, variant)
    assert r.solved and is_solved(r.grid) and givens_preserved(puzzle, r.grid)


def test_naive_solves_and_matches_csp():
    a = sudoku_naive.solve(EASY)
    b = sudoku_csp.solve(EASY)
    assert a.solved and a.grid == b.grid


def test_all_solvers_agree_on_unique_benchmark_puzzles():
    with DATA.open() as f:
        rows = list(csv.DictReader(f))[:8]
    for row in rows:
        truth = parse(row["solution"])
        assert sudoku_csp.solve(row["puzzle"], "csp-propagation").grid == truth
        assert sudoku_csp.solve(row["puzzle"], "csp-mrv-fc").grid == truth


@pytest.mark.skipif(not sudoku_cpsat.available(), reason="ortools not installed")
def test_cpsat_agrees_with_hand_written_solver():
    assert sudoku_cpsat.solve(HARD).grid == sudoku_csp.solve(HARD).grid


def test_unsolvable_puzzle_is_reported_not_crashed():
    for solver in (sudoku_naive.solve, lambda p: sudoku_csp.solve(p, "csp-propagation"),
                   lambda p: sudoku_csp.solve(p, "csp-mrv-fc")):
        r = solver(UNSOLVABLE)
        assert not r.solved and r.status == "unsolvable"


def test_clashing_givens_raise():
    from puzzlesuite.sudoku import InvalidPuzzle

    with pytest.raises(InvalidPuzzle):
        sudoku_csp.solve("11" + "0" * 79)


def test_empty_grid_is_solvable():
    r = sudoku_csp.solve("0" * 81)
    assert r.solved and is_solved(r.grid)


def test_csp_heuristics_beat_naive_baseline_on_hard_puzzle():
    naive = sudoku_naive.solve(HARD)
    full = sudoku_csp.solve(HARD, "csp-propagation")
    mrv = sudoku_csp.solve(HARD, "csp-mrv-fc")
    assert full.nodes < naive.nodes / 100
    assert mrv.nodes < naive.nodes


def test_mrv_never_worse_than_static_order_on_hard_puzzle():
    assert sudoku_csp.solve(HARD, "csp-mrv-fc").nodes < sudoku_csp.solve(HARD, "csp-fc").nodes


def test_node_limit_is_respected():
    r = sudoku_naive.solve(HARD, node_limit=100)
    assert r.status == "limit" and not r.solved and r.nodes <= 100


def test_solution_counter_detects_multiple_solutions():
    counter = sudoku_csp.CSPSolver("c", mrv=True, propagate=True)
    assert counter.count_solutions(HARD, 2) == 1
    assert counter.count_solutions("0" * 81, 2) == 2  # capped at limit


def test_generator_yields_unique_puzzle_with_requested_clue_count():
    puzzle, solution = generate(30, seed=7)
    assert sum(1 for ch in puzzle if ch != "0") <= 32
    counter = sudoku_csp.CSPSolver("c", mrv=True, propagate=True)
    assert counter.count_solutions(puzzle, 2) == 1
    assert sudoku_csp.solve(puzzle).grid == parse(solution)


def test_generator_is_deterministic():
    assert generate(32, seed=3) == generate(32, seed=3)
