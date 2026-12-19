import pytest

from puzzlesuite import eight_puzzle as e


def test_goal_needs_zero_moves():
    for s in e.STRATEGIES:
        assert e.solve(e.GOAL, s).cost == 0


def test_solvability_parity():
    assert e.is_solvable(e.GOAL)
    assert not e.is_solvable((1, 2, 3, 4, 5, 6, 8, 7, 0))  # classic unsolvable swap


def test_unsolvable_state_raises():
    with pytest.raises(e.UnsolvableError):
        e.solve((1, 2, 3, 4, 5, 6, 8, 7, 0), "astar-manhattan")


def test_parse_validation():
    assert e.parse("123456780") == e.GOAL
    with pytest.raises(ValueError):
        e.parse("112345670")


@pytest.mark.parametrize("seed", range(6))
def test_optimal_strategies_agree_on_cost(seed):
    start = e.scramble(22, seed)
    costs = {s: e.solve(start, s).cost for s in ("bfs", "ucs", "astar-misplaced", "astar-manhattan")}
    assert len(set(costs.values())) == 1


@pytest.mark.parametrize("seed", range(4))
def test_astar_expands_fewer_nodes_than_bfs(seed):
    start = e.scramble(30, seed)
    assert e.solve(start, "astar-manhattan").expanded < e.solve(start, "bfs").expanded
    assert e.solve(start, "astar-manhattan").expanded <= e.solve(start, "astar-misplaced").expanded


def test_greedy_is_fast_but_can_be_suboptimal():
    start = e.scramble(30, 1)  # BFS cost 24, greedy finds a much longer path
    g, b = e.solve(start, "greedy-manhattan"), e.solve(start, "bfs")
    assert g.cost >= b.cost and g.expanded < b.expanded


def test_returned_path_is_a_legal_move_sequence():
    start = e.scramble(18, 5)
    r = e.solve(start, "astar-manhattan")
    assert r.path[0] == start and r.path[-1] == e.GOAL
    for a, b in zip(r.path, r.path[1:]):
        assert b in set(e.neighbors(a))
    assert len(r.path) - 1 == r.cost


def test_manhattan_is_admissible_and_dominates_misplaced():
    for seed in range(10):
        start = e.scramble(20, seed)
        true_cost = e.solve(start, "bfs").cost
        assert e.misplaced(start) <= e.manhattan(start) <= true_cost
