# AGENTS.md - context for AI coding agents

## Project
Puzzle Solver Suite: Sudoku as a CSP (naive baseline, forward checking, MRV, AC-3, propagation, OR-Tools),
explainable logic rules + a PEAS hint agent, and 8-puzzle search (BFS/UCS/greedy/A*). See README.md.

## Commands
- Run tests: `python -m pytest` (must stay green; ~15 s)
- Demo: `python -m puzzlesuite demo`
- Benchmark: `python -m puzzlesuite benchmark` (or `--stage sudoku|eight|agent|report`)
- Regenerate data: `python scripts/make_benchmark_data.py`; diagram: `python scripts/make_architecture.py`

## Structure
`puzzlesuite/` library (one module per technique), `tests/` pytest, `data/` benchmark puzzles,
`results/` generated outputs (commit them; they back the claims in README), `scripts/` generators.

## Conventions
- Python 3.10+, type hints, standard library only in solver modules (OR-Tools/matplotlib only in cpsat/benchmark).
- Every Sudoku solver returns `SolveResult`; `nodes` = value assignments tried by the search.
- Candidate/domain sets are int bitmasks (bit d set = digit d possible).
- Solvers must never return an invalid grid: `CSPSolver.solve` self-checks with `is_solved`.
- New technique => add a flag/variant, a test, a benchmark column, and a line in DECISIONS.md.

## Constraints
- Do not add network calls, API keys or file writes outside `results/`.
- Do not change numbers in README/results by hand; re-run the benchmark and update the text from `results/summary.md`.
- Do not weaken the baseline (`sudoku_naive.py`) - comparisons must stay fair.
- Keep each logic rule sound: `tests/test_logic_and_agent.py` checks every hint against known solutions.
