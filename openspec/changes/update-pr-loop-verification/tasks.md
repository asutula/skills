# Verify PR-loop archives in Starter v3 projects

Follow the [archive design](design.md). Keep tests offline and use disposable Git worktrees.

## 1. Gate the Workmux archive commit

- [x] 1.1 Reproduce the silent skip in `tests/test_workmux.py` with a v3-only coder checkout. Extend the existing OpenSpec loop fixture to trace archive, sync, commands, commit, push and readiness independently of the source checkout.
- [x] 1.2 Implement archive-only command selection in `loop.py` and Starter detection in `plan.py`. Test WMX-26, WMX-30 and WMX-31 with absent, malformed, conflicting, wrong-stage and retired selections, literal shell characters, no application checks, unrelated Copier answers and non-Starter projects with and without explicit checks.
- [x] 1.3 Run checks between sync verification and staging in `plan.archive`. For WMX-27 and WMX-11 assert the interpreter, working directory, synced contents, order and new commit. Cover an Apex-like `pnpm check` stand-in, multiple checks, a Python-only project without pnpm and a legacy decoy that must never run. Verify fresh reviews, evidence and CI on the published SHA.
- [x] 1.4 For WMX-28, WMX-29 and WMX-12 simulate a missing runner with remaining Starter markers, nonzero exits, unavailable executables and timeouts. Assert useful diagnostics, short-circuiting, unchanged HEAD and staged checklist tree, no archive push or readiness, and safe inspection. Recheck pending and late CI, reversal after feedback, renewed selection and review evidence, WMX-08 through WMX-10, WMX-21 through WMX-25 and plain prompts.

## 2. Explain shared verification

- [x] 2.1 Update the escaped matcher in `skills/rex-pr-loop/scripts/activity.py` and simulated command in `demo.py`. In `tests/test_activity.py` verify ACT-02 through ACT-04 and ACT-07 with pane histories, safe labels, unrelated and retired paths, and offline demo events. Recheck ACT-05 and ACT-06 so display events cannot authorize handoff.
- [x] 2.2 Update `skills/workmux-pr-loop/SKILL.md` and `README.md` with archive selection, failure recovery and linked and vendored refresh examples. Search all of `skills/` for literal and escaped retired references. Confirm no v2 fallback, inferred shell commands, registry or default package manager.

## 3. Verify the distributed skills

- [x] 3.1 Run focused unittest discovery for `test_workmux.py` and `test_activity.py`, then `python3 -m unittest discover -s tests -v` and the current contributor checks (`python3 scripts/check.py` on the v2 baseline). Keep contributor verification separate from target execution.
- [ ] 3.2 Reconcile the code, contracts, concurrent diagnostics work and knowledge. Record observations for all 12 scoped IDs and run `python3 openspec/acceptance.py check update-pr-loop-verification`. Report changed files, results, limitations and downstream refresh steps.
