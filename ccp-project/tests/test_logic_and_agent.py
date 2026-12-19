import csv
from pathlib import Path

from puzzlesuite.agent import HintAgent
from puzzlesuite.sudoku import parse
from puzzlesuite.sudoku_logic import State, diagnose, naked_pair, naked_single, pointing_pair, solve_logically

EASY = "003020600900305001001806400008102900700000008006708200002609500800203009005010300"
HARD = "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
UNSOLVABLE = "123456780" + "000000009" + "0" * 63
DATA = Path(__file__).resolve().parents[1] / "data" / "sudoku_benchmark.csv"


def rows():
    with DATA.open() as f:
        return list(csv.DictReader(f))


def test_naked_single_rule_fires_on_forced_cell():
    # row 1 has 1-8, so R1C9 must be 9 (column 9 is empty here)
    grid = parse("123456780" + "0" * 72)
    h = naked_single(State.from_grid(grid))
    assert h is not None and (h.cell, h.digit) == (8, 9)
    assert "R1C9" in h.explanation


def test_easy_puzzle_is_solved_by_logic_alone():
    res = solve_logically(parse(EASY))
    assert res.solved and res.grade == "easy"


def test_hard_puzzle_is_graded_hard():
    assert solve_logically(parse(HARD)).grade == "hard"


def test_logic_rules_are_sound_on_all_benchmark_puzzles():
    """Every placement and every elimination must agree with the known solution."""
    for row in rows():
        truth = parse(row["solution"])
        res = solve_logically(parse(row["puzzle"]))
        for h in res.steps:
            if h.kind == "place":
                assert truth[h.cell] == h.digit, row["name"]
            else:
                assert all(truth[c] != d for c, d in h.eliminations), row["name"]
        assert not res.state.contradiction()


def test_pointing_and_pair_rules_fire_somewhere_in_benchmark():
    seen = set()
    for row in rows():
        for h in solve_logically(parse(row["puzzle"])).steps:
            seen.add(h.rule)
    assert {"naked single", "hidden single"} <= seen
    assert seen & {"pointing pair", "naked pair"}


def test_diagnose_explains_both_kinds_of_inconsistency():
    assert "twice" in diagnose(parse("11" + "0" * 79))[0]
    assert "no legal digit" in diagnose(parse(UNSOLVABLE))[0]
    assert diagnose(parse(EASY)) == []


def test_agent_reports_inconsistency_instead_of_hinting():
    assert HintAgent().act(parse(UNSOLVABLE)).kind == "inconsistent"


def test_agent_falls_back_to_lookahead_when_logic_is_stuck():
    agent = HintAgent()
    final, hints = agent.play(parse(HARD))
    assert any(h.rule == "csp look-ahead" for h in hints)
    from puzzlesuite.sudoku import is_solved

    assert is_solved(final)


def test_agent_hints_never_contradict_solution():
    for row in rows():
        truth = parse(row["solution"])
        final, hints = HintAgent().play(parse(row["puzzle"]))
        assert final == truth, row["name"]
        assert all(truth[h.cell] == h.digit for h in hints if h.kind == "place"), row["name"]


def test_rule_functions_return_none_on_solved_grid():
    s = State.from_grid(parse(rows()[0]["solution"]))
    assert naked_pair(s) is None and pointing_pair(s) is None and naked_single(s) is None
