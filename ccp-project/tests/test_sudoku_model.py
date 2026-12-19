import pytest

from puzzlesuite import sudoku
from puzzlesuite.sudoku import InvalidPuzzle

EASY = "003020600900305001001806400008102900700000008006708200002609500800203009005010300"
# Row 1 holds 1-8 so R1C9 needs a 9, but column 9 already has a 9: no direct clash, yet unsolvable.
UNSOLVABLE = "123456780" + "000000009" + "0" * 63


def test_parse_accepts_dots_zeros_and_whitespace():
    a = sudoku.parse(EASY)
    b = sudoku.parse(EASY.replace("0", ".") + "\n")
    assert a == b and len(a) == 81


@pytest.mark.parametrize("bad", ["123", "x" * 81, "1" * 80, ""])
def test_parse_rejects_malformed(bad):
    with pytest.raises(InvalidPuzzle):
        sudoku.parse(bad)


def test_validate_detects_duplicate_in_row_column_and_box():
    row = "11" + "0" * 79
    col = "1" + "0" * 8 + "1" + "0" * 71
    box = "1" + "0" * 9 + "1" + "0" * 70
    for text in (row, col, box):
        with pytest.raises(InvalidPuzzle):
            sudoku.validate(sudoku.parse(text))


def test_units_and_peers_have_expected_sizes():
    assert len(sudoku.ALL_UNITS) == 27
    assert all(len(u) == 9 for u in sudoku.ALL_UNITS)
    assert all(len(p) == 20 for p in sudoku.PEERS)


def test_candidates_respect_peers():
    grid = sudoku.parse(EASY)
    cands = sudoku.candidates(grid)
    for cell in range(81):
        if grid[cell] == 0:
            for p in sudoku.PEERS[cell]:
                if grid[p]:
                    assert not cands[cell] & (1 << grid[p])
