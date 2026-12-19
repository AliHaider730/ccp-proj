# Puzzle Solver Suite (CCP, Option C02)

An explainable puzzle-solving system that treats **Sudoku as a Constraint Satisfaction Problem** and the
**8-puzzle as a state-space search problem**, then compares every technique against a naive baseline.

- **Course:** Introduction to Artificial Intelligence, Sections A7/A8/A9, UMT
- **Catalogue option:** C02 - Intelligent puzzle solver suite (Tier C)
- **Team:** see [CONTRIBUTING.md](CONTRIBUTING.md)

## Problem statement

Puzzle solvers are easy to write and slow to write *well*. Naive backtracking on a hard Sudoku explores
hundreds of thousands of states; the same puzzle needs a few dozen with the right AI techniques. Learners also
need *explanations*, not just answers. This project:

1. solves Sudoku with a configurable CSP engine and measures what each technique buys;
2. explains Sudoku moves with an inference-rule engine ("hidden single in row 4...");
3. wraps both in a goal-based **hint agent** that picks the simplest sufficient reasoning;
4. compares uninformed and informed search on the 8-puzzle;
5. validates everything with tests and baseline comparisons.

## Features

| Command | What it does |
|---|---|
| `solve <puzzle> --solver S` | Solve a Sudoku with `naive`, `csp-fc`, `csp-mrv-fc`, `csp-ac3-mrv-fc`, `csp-propagation` or `cpsat` |
| `hint <puzzle>` | One explained hint (or an explanation of why the grid is inconsistent) |
| `walkthrough <puzzle>` | Full step-by-step explained solution from the agent |
| `grade <puzzle>` | Difficulty grade from the logic rules (easy / medium / hard) |
| `generate --clues N --seed K` | Unique-solution puzzle generator (deterministic) |
| `eight [--state 283164705 \| --depth 30]` | 8-puzzle with BFS, UCS, greedy, A* (misplaced / Manhattan) |
| `benchmark [--stage ...]` | Re-run all baseline comparisons, write `results/` |
| `demo` | 1-minute tour (used for the recorded demonstration) |

Puzzles are 81-character strings (`0` or `.` = empty).

## Course topics mapped to working components

| Course topic | Component | Evidence |
|---|---|---|
| **Constraint satisfaction** | `sudoku_csp.py`: variables = 81 cells, domains = bitmasks, constraints = 27 all-different units; forward checking, MRV + degree, AC-3, naked/hidden-single propagation | `tests/test_sudoku_solvers.py`, `results/summary.md` |
| **Uninformed + informed search** | `eight_puzzle.py`: BFS, UCS, greedy best-first, A* with two admissible heuristics | `tests/test_eight_puzzle.py` (optimality, admissibility, path legality), `results/summary.md` |
| **Logic and knowledge representation** | `sudoku_logic.py`: candidate-set knowledge base + 4 sound inference rules, explanations, consistency diagnosis | `tests/test_logic_and_agent.py` (soundness on all 27 puzzles) |
| **Agents and PEAS** | `agent.py`: `HintAgent` (PEAS documented in the module) - consistency check, then logic, then CSP look-ahead | `tests/test_logic_and_agent.py`, `results/hint_agent_results.csv` |

Architecture diagram: [`docs/architecture.png`](docs/architecture.png) - workflow: [FLOW.md](FLOW.md).

## Independent exploration (beyond the classroom)

1. **Google OR-Tools CP-SAT** (`sudoku_cpsat.py`) - an industrial CSP/SAT solver, used as a cross-check and
   speed reference. *Limitation:* it is a black box; its "nodes" column is `NumBranches` and is not directly
   comparable to our search-node counts.
2. **Bitmask-domain constraint propagation (Norvig-style assign/eliminate) and AC-3** - beyond the textbook
   backtracking + forward-checking. *Limitation found by measurement:* AC-3 on binary `!=` constraints adds almost
   nothing over MRV + forward checking (median 89 vs 99 nodes); the gain comes from the **hidden-single**
   inference that binary arcs cannot express.
3. **pytest** for a reproducible verification suite (65 tests).

## Baselines and headline results

Full tables: [`results/summary.md`](results/summary.md); plots: `results/*.png`; raw data: `results/*.csv`.
27 Sudoku puzzles (24 generated with unique solutions, 3 from public collections) and 30 8-puzzle instances.

| Solver | Solved | Median nodes | Mean nodes | Max time |
|---|---|---|---|---|
| naive backtracking (**baseline**) | 23/27 | 6,989 | 59,272 | 1.2 s |
| CSP: forward checking only | 24/27 | 1,470 | 43,339 | 10.0 s (limit) |
| CSP: + MRV/degree | 27/27 | 99 | 932 | 1.3 s |
| CSP: + AC-3 | 27/27 | 89 | 923 | 1.3 s |
| CSP: + naked/hidden-single propagation | 27/27 | 0 | 7 | 24 ms |
| OR-Tools CP-SAT | 27/27 | 0 | 90 | 13 ms |

8-puzzle, hard instances (walk 40, mean over 10): BFS expands 49,472 states; A* + Manhattan expands **786** with the
same optimal cost (19.6); greedy expands 196 but is optimal in only 1/10 cases (mean cost 36.0).
Hint agent: solved 27/27 puzzles with **0** hints contradicting the true solution.

Honest notes: naive runs that hit the 300,000-node / 5 s limit are counted as unsolved and plotted at the cap;
bars at the floor of the log plot mean 0 search nodes (solved by propagation alone). Times are machine-dependent.

## Installation and execution

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m puzzlesuite demo                              # quick tour
python -m puzzlesuite solve 800000000003600000070090200050007000000045700000100030001000068008500010090000400 --solver csp-propagation
python -m puzzlesuite walkthrough 003020600900305001001806400008102900700000008006708200002609500800203009005010300
python -m puzzlesuite eight --depth 30 --seed 1
python -m pytest                                        # 65 tests
python -m puzzlesuite benchmark                         # ~1.5 minutes; or run --stage sudoku|eight|agent|report
```

Requires Python 3.10+. The core solvers have no third-party dependencies; OR-Tools and matplotlib are only used
for the comparison solver and plots. No API keys, no network access, no files are modified outside `results/`.

## Safety and data

All data is synthetic or from public puzzle collections. The program is read-only except for writing
`results/` when benchmarking. Invalid input is rejected with an explanation (`InvalidPuzzle`, `UnsolvableError`).

## Repository map

```
puzzlesuite/   sudoku.py  sudoku_naive.py  sudoku_csp.py  sudoku_cpsat.py  sudoku_logic.py
               sudoku_generator.py  agent.py  eight_puzzle.py  benchmark.py  cli.py
tests/         pytest suite        data/      benchmark puzzles (CSV)
results/       benchmark CSVs, summary.md, plots        scripts/  data + diagram generators
docs/          architecture.png    *.md       AGENTS, DECISIONS, FLOW, AI_USAGE, CONTRIBUTING, REFLECTION
```
