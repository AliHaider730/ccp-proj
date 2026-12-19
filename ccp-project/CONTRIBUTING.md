# CONTRIBUTING.md - team responsibilities

> Fill in the real names, GitHub accounts and what each person actually did before submission.
> The split below is a **proposal** that matches the module boundaries; the assessor checks it against `git log`.

| Member | GitHub | Proposed ownership | Files |
|---|---|---|---|
| Rana Ali Haider | AliHaider730 | Sudoku CSP engine and baseline: bitmask domains, forward checking, MRV, AC-3, propagation, naive baseline, generator | `sudoku.py`, `sudoku_naive.py`, `sudoku_csp.py`, `sudoku_generator.py`, `tests/test_sudoku_*.py` |
| Member 2 (TODO) | TODO | Logic rules and hint agent: candidate KB, 4 inference rules, diagnosis, PEAS agent, CLI | `sudoku_logic.py`, `agent.py`, `cli.py`, `tests/test_logic_and_agent.py`, `tests/test_cli.py` |
| Member 3 (TODO) | TODO | 8-puzzle search, OR-Tools exploration, benchmark harness, plots and results | `eight_puzzle.py`, `sudoku_cpsat.py`, `benchmark.py`, `tests/test_eight_puzzle.py`, `results/` |

## Shared responsibilities
All members: documentation review, DECISIONS.md/FLOW.md updates for their modules, recorded demo, viva preparation
(every member must be able to explain the *whole* system).

## Workflow
- Branch per feature (`feature/csp-ac3`, `feature/logic-rules`, `feature/eight-puzzle`), pull request, one review.
- Issues for each module and for each benchmark question; commit with your own account.
- Meaningful, incremental commits only (at least 20 in total); no artificial splitting.
- Before merging: `python -m pytest` must pass.
