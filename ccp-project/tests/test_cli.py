import pytest

from puzzlesuite.cli import main

EASY = "003020600900305001001806400008102900700000008006708200002609500800203009005010300"


def test_solve_command_succeeds(capsys):
    assert main(["solve", EASY]) == 0
    assert "Solved with csp-propagation" in capsys.readouterr().out


def test_solve_command_rejects_bad_input(capsys):
    assert main(["solve", "123"]) == 1
    assert "Error" in capsys.readouterr().err


def test_solve_command_reports_unsolvable(capsys):
    assert main(["solve", "123456780" + "000000009" + "0" * 63]) == 2


def test_hint_grade_and_walkthrough(capsys):
    assert main(["hint", EASY]) == 0
    assert main(["grade", EASY]) == 0
    assert main(["walkthrough", EASY]) == 0
    assert "easy" in capsys.readouterr().out


def test_eight_command_and_unsolvable(capsys):
    assert main(["eight", "--state", "123456780"]) == 0
    assert main(["eight", "--state", "123456870"]) == 1


def test_generate_command(capsys):
    assert main(["generate", "--clues", "34", "--seed", "1"]) == 0
    assert len(capsys.readouterr().out.strip()) == 81


def test_demo_runs(capsys):
    assert main(["demo"]) == 0


@pytest.mark.parametrize("solver", ["naive", "csp-fc", "csp-propagation"])
def test_solver_flag(solver):
    assert main(["solve", EASY, "--solver", solver]) == 0
