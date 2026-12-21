"""Standard behaviour kit (TCK-20261218-A-STANDARD-BEHAVIOUR-KIT-RUNS-BASE-AGAINST-HEAD-IN-ONE-COMMAND-WITH-ONE-REPORT).

One command runs a PR's base against its head and writes one report. Nothing in this package imports ``src``: it shells out to the tools (ruff, mypy, code health,
import contracts) inside detached worktrees, so its unit tests run on GitHub CI. Plan: docs/plans/test_architecture/standard_behaviour_kit.md.
"""
