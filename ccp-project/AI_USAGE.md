# AI_USAGE.md

## Tools
- **Claude (Anthropic, claude.ai chat)** - planning the architecture, generating the first version of the code,
  tests and documentation, and debugging.
- Team members add any other tool they personally used (Cursor, Copilot, Claude Code, ...) in the table at the bottom.

## Development strategy (Plan -> Explore -> Build -> Verify -> Reflect)
1. **Plan:** the CCP brief (PDF) was given to the assistant together with the chosen option (C02). Specification:
   solve Sudoku and comparable puzzles, give hints, compare search methods on increasingly hard inputs against naive
   backtracking; three course topics; acceptance = tests + benchmark vs. baseline.
2. **Explore:** compared CSP techniques (forward checking, MRV, AC-3, propagation) and chose OR-Tools CP-SAT as the
   off-the-shelf comparison solver.
3. **Build:** incremental modules - model -> naive baseline -> CSP -> logic rules -> agent -> 8-puzzle -> benchmark -> CLI.
4. **Verify:** 65 pytest tests, cross-checking every solver against every other and against known solutions,
   plus soundness checks of each logic rule on all 27 benchmark puzzles.
5. **Reflect:** see REFLECTION.md.

## Representative prompts
| # | Prompt (summarised) | Outcome |
|---|---|---|
| 1 | "Here is the CCP brief; build my project according to these requirements" (repository link provided) | Assistant asked which catalogue option; the repo page could not be fetched (rate limit), so the project was built from scratch |
| 2 | Choice: "C02 Puzzle solver suite (CSP, search, logic)" | Chosen option; mapped to CSP + search + logic + agents/PEAS |
| 3 | (assistant-internal planning prompt) "Design solvers so each technique can be switched on independently for an ablation" | One configurable `CSPSolver` with `mrv` / `ac3` / `propagate` flags (DECISIONS D3) |
| 4 | **Team: add your own prompts here** (e.g. asking for an explanation of AC-3, asking for a new test) | |

## Validation of AI-generated code (what was checked, what was wrong)
- **Bug caught by running the code:** in forward-checking mode, cells whose domain shrank to one digit were treated as
  assigned without being removed from peers (could produce an invalid grid). Found during a smoke test where MRV looked
  suspiciously worse than static ordering; fixed (DECISIONS D6) and a defensive `is_solved` self-check added.
- **Benchmark runtime:** the first full benchmark exceeded the execution limit because the naive baseline and the
  plain forward-checking variant take tens of seconds on 17-clue puzzles; limits were added and are documented.
- **Weak test removed:** an AI-written "dead-end" agent test asserted almost nothing; it was deleted rather than kept
  as false assurance.
- **Surprising results kept as-is:** AC-3 adds almost nothing over MRV+FC; the naive baseline solves the "Inkala" puzzle
  in ~50k nodes. These were not tuned away.
- Every number in README.md is copied from `results/summary.md`, produced by `python -m puzzlesuite benchmark`.

## Individual AI usage (each member completes before submission)
| Member | Tools used | What AI produced for them | What they verified or changed by hand |
|---|---|---|---|
| Member 1 | TODO | TODO | TODO |
| Member 2 | TODO | TODO | TODO |
| Member 3 | TODO | TODO | TODO |
