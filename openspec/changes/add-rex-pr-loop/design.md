# Coordination across Rex and GitHub

The current agent invokes a Python runner bundled with the skill. Rex hosts each Codex turn in a labeled terminal. A fresh process reads the plan, commit and confirmed discussion each turn, so recovery does not depend on terminal text or a model conversation. Python can check structured results and test failures without a running Rex server. A Lua action could later launch the same runner.

Use a trusted local checkout and a new branch per run. The coder supplies paths and text for publication. Only the runner handles Git writes and GitHub publication on the coder's behalf. Reviewer shells are read-only. This assumes trusted project configuration and local tools. Shell sandbox settings alone do not isolate credentials or connected tools.

A review round uses a single verified PR revision. Only comments created by this run and read back by ID carry decisions. A disputed finding can be answered without an empty commit. Cap rounds and waits, preserve the worktree and worker outputs on failure, and surface ambiguous writes for manual inspection. Automatically replaying a timed-out push or comment could duplicate work.
