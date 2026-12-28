# Upgrade this repository to Starter 3.0.1

Follow the [migration sequence](design.md). Keep the distributed skill changes separate.

## 1. Preserve the skills suite before switching

- [x] 1.1 Confirm `update-pr-loop-verification` has landed. Recheck active workflows, `.copier-answers.yml`, the registry, legacy callers, job triggers and GitHub rules. Compare `python3 scripts/check.py` with direct unittest discovery on the v2 baseline and record the suite size and prerequisites.
- [x] 1.2 Add a separate `Skills tests` job to `.github/workflows/checks.yml` with Git, Python and pinned OpenSpec available. Run the full offline discovery command on pull requests, all pushes, merge groups and manual dispatch. Keep the old job during this phase and commit the new coverage first.
- [x] 1.3 Verify the new job on a passing revision and an isolated failing assertion in authorized CI. Compare test coverage and event filters with the baseline, including feature pushes for VER-05. Preserve any existing required application coverage and hold the switch if results or protection are unresolved.

## 2. Adopt the managed release

- [x] 2.1 Recompare both pre-existing untracked files with the release. Preserve them and unrelated work while using a clean migration checkout. Update with Copier 9.19.1 pinned to `v3.0.1`. Review all generated paths against the release, confirm the source and pin, and resolve any conflicts or unexpected removals.
- [x] 2.2 In the same upgrade, retire `scripts/check.py`, `scripts/app-tests.json`, the combined job and obsolete setup. Check that only `.github/workflows/starter.yml` supplies `Verify contracts and knowledge` and that the project workflow still runs all tests independently.
- [x] 2.3 Update `AGENTS.md` and `README.md` for setup, commands, CI ownership and future updates. For VER-03 trace a sample archive through both final-tree checks and failure reporting. Review current callers and OKF prose and code references, including `rex/workmux-targets`. Correct project guidance through attributed edits as needed, preserve history and run `python3 scripts/check_knowledge.py`.
- [x] 2.4 Check every active change with `python3 openspec/workflow.py check <name>`. Stop on drift for user impact review as described in the design. Coordinate any outstanding diagnostics task correction separately. Verify all baselines pass after authorized reviews, including this change's own baseline.

## 3. Verify the split

- [x] 3.1 For VER-01 and VER-02 run `python3 .starter/check.py` and `python3 -m unittest discover -s tests -v` separately on a clean checkout. Compare suite coverage with the baseline. In disposable copies break one test and one shared check independently, confirm opposite exit outcomes and verify a clean rerun.
- [x] 3.2 Verify VER-04 through VER-06 against the workflow definitions and hosted runs. Check the draft PR and branch push results at the tested SHA, main push filtering, manual dispatch and merge-group coverage. On an isolated failing revision observe a red skills job and green shared job. Confirm both pass on the migration revision and retain run references.
- [x] 3.3 Reconcile code, contracts, knowledge, active changes and evidence. Record observations for VER-01 through VER-06, run `python3 openspec/acceptance.py check upgrade-starter-v3` and confirm no historical evidence was rewritten.

After archive, rerun shared verification and full test discovery on the final tree. Report both results and any outstanding CI or review issues.
