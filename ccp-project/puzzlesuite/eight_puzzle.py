"""The 8-puzzle solved with uninformed and informed search.

State  : tuple of 9 ints (0 = blank), row-major.   Goal: (1,2,3,4,5,6,7,8,0).
Actions: slide the blank up/down/left/right, each with step cost 1.

Strategies compared:
    bfs               - uninformed, optimal for unit costs
    ucs               - uniform-cost search (equals BFS here; kept to show the equivalence)
    greedy-manhattan  - informed, f = h, fast but NOT optimal
    astar-misplaced   - A* with the (admissible) misplaced-tiles heuristic
    astar-manhattan   - A* with the (admissible, dominating) Manhattan heuristic
"""
from __future__ import annotations

import heapq
import itertools
import random
import time
from collections import deque
from dataclasses import dataclass

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)
STRATEGIES = ["bfs", "ucs", "greedy-manhattan", "astar-misplaced", "astar-manhattan"]


class UnsolvableError(ValueError):
    pass


def parse(text: str) -> tuple[int, ...]:
    digits = [int(ch) for ch in text if ch.isdigit()]
    if sorted(digits) != list(range(9)):
        raise ValueError("An 8-puzzle state must contain each digit 0-8 exactly once.")
    return tuple(digits)


def is_solvable(state: tuple[int, ...]) -> bool:
    """Logic check: a 3x3 state is solvable iff its inversion count is even."""
    tiles = [t for t in state if t]
    inversions = sum(1 for i in range(8) for j in range(i + 1, 8) if tiles[i] > tiles[j])
    return inversions % 2 == 0


def neighbors(state: tuple[int, ...]):
    z = state.index(0)
    r, c = divmod(z, 3)
    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nr, nc = r + dr, c + dc
        if 0 <= nr < 3 and 0 <= nc < 3:
            n = nr * 3 + nc
            lst = list(state)
            lst[z], lst[n] = lst[n], lst[z]
            yield tuple(lst)


def misplaced(state: tuple[int, ...]) -> int:
    return sum(1 for i, t in enumerate(state) if t and t != GOAL[i])


def manhattan(state: tuple[int, ...]) -> int:
    total = 0
    for i, t in enumerate(state):
        if t:
            gi = t - 1
            total += abs(i // 3 - gi // 3) + abs(i % 3 - gi % 3)
    return total


@dataclass
class EightResult:
    solver: str
    solved: bool
    cost: int
    path: list[tuple[int, ...]]
    expanded: int
    generated: int
    max_frontier: int
    time_ms: float


def _path(parent: dict, state: tuple[int, ...]) -> list[tuple[int, ...]]:
    out = [state]
    while parent[state] is not None:
        state = parent[state]
        out.append(state)
    return out[::-1]


def solve(start: tuple[int, ...], strategy: str = "astar-manhattan") -> EightResult:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy {strategy}")
    if not is_solvable(start):
        raise UnsolvableError("This 8-puzzle state is unsolvable (odd number of inversions).")
    t0 = time.perf_counter()
    expanded = generated = max_frontier = 0
    parent: dict = {start: None}

    def finish(state):
        p = _path(parent, state)
        return EightResult(strategy, True, len(p) - 1, p, expanded, generated, max_frontier,
                           (time.perf_counter() - t0) * 1000)

    if start == GOAL:
        return finish(start)

    if strategy == "bfs":
        frontier = deque([start])
        while frontier:
            max_frontier = max(max_frontier, len(frontier))
            s = frontier.popleft()
            expanded += 1
            for n in neighbors(s):
                if n not in parent:
                    parent[n] = s
                    generated += 1
                    if n == GOAL:
                        return finish(n)
                    frontier.append(n)
    else:
        h = {
            "ucs": lambda s: 0,
            "greedy-manhattan": manhattan,
            "astar-misplaced": misplaced,
            "astar-manhattan": manhattan,
        }[strategy]
        greedy = strategy == "greedy-manhattan"
        counter = itertools.count()
        best_g = {start: 0}
        heap = [(h(start), next(counter), 0, start)]
        closed: set = set()
        while heap:
            max_frontier = max(max_frontier, len(heap))
            _, _, g, s = heapq.heappop(heap)
            if s in closed:
                continue
            if s == GOAL:
                return finish(s)
            closed.add(s)
            expanded += 1
            for n in neighbors(s):
                ng = g + 1
                if n in closed:
                    continue
                if greedy:
                    if n in parent:
                        continue
                    parent[n] = s
                    best_g[n] = ng
                elif ng < best_g.get(n, 1 << 30):
                    best_g[n] = ng
                    parent[n] = s
                else:
                    continue
                generated += 1
                f = h(n) if greedy else ng + h(n)
                heapq.heappush(heap, (f, next(counter), ng, n))
    raise RuntimeError("search exhausted without reaching the goal")  # unreachable for solvable states


def scramble(depth: int, seed: int) -> tuple[int, ...]:
    """Random walk of ``depth`` moves away from the goal (never undoing the previous move)."""
    rng = random.Random(seed)
    state, prev = GOAL, None
    for _ in range(depth):
        options = [n for n in neighbors(state) if n != prev]
        prev, state = state, rng.choice(options)
    return state


def pretty(state: tuple[int, ...]) -> str:
    return "\n".join(" ".join(str(t) if t else "_" for t in state[r * 3:r * 3 + 3]) for r in range(3))
