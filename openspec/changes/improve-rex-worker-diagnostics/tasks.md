# Improve Rex worker diagnostics

Follow the [design and example pane output](design.md). Use synthetic events and local fixtures.

## 1. Explain tool outcomes

- [ ] 1.1 Preserve safe operation labels in `activity.py` and `pane.py` for all four CLIs. Verify DIAG-01 and DIAG-02 in `tests/test_activity.py` with interleaved calls, multiple results, missing IDs and reused IDs across turns.
- [ ] 1.2 Classify interruptions and summarize recognized failures. Verify DIAG-03 through DIAG-05 with SIGINT and marker-only cases at exit 1, exit 130, ordinary failures, explicit test counts, retries, missing tools, OKF misses, permission errors and timeouts.
- [ ] 1.3 Verify DIAG-06 by inspecting rendered scrollback and decoded Rex status messages for hostile control sequences, secrets, misleading output, malformed events and oversized input. Confirm subsequent events remain visible.

## 2. Improve worker setup

- [ ] 2.1 Trace command resolution from the runner through the worker CLI to a nested shell. Correct tool discovery in the affected launch or command environment. Verify DIAG-07 in a disposable worktree by executing stand-ins for `mise` and `openspec` from nonstandard locations after a PATH reset.
- [ ] 2.2 Verify DIAG-08 with absent optional tools, restricted reviewers and denied operations. Check Git environment isolation, existing sandbox modes and the direct Rex exit path in launcher tests.
- [ ] 2.3 Update shared worker prompts for projects using OKF. Verify DIAG-09 in coder and reviewer prompts with a sample project search and exact ID reuse. Check that workers without OKF retain their existing tool restrictions.

## 3. Verify the review loop

- [ ] 3.1 Exercise DIAG-10 in simulated review rounds with tool failures followed by valid results and apparent tool success followed by failed, uncertain, blocked or invalid turns. Confirm no premature publication or handoff. Recheck exit recovery, review and hosted CI tests.
- [ ] 3.2 Document the activity labels, setup limits and private diagnostics in the skill and README. Review code, contracts, evidence and knowledge. Record and check acceptance for DIAG-01 through DIAG-10 and run both `python3 .starter/check.py` and `python3 -m unittest discover -s tests -v` on the final tree.
