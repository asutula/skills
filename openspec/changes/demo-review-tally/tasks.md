# Demonstrate a review tally

Read the [planned review exercise](proposal.md#planned-review-exercise) before implementation and each review. Prefix the PR title with `[Demo, do not merge]`. Reserve the extra documentation example for the Spec reviewer's first inline request.

## 1. Count the findings

- [x] 1.1 Add the standalone standard-library script `demo/review_tally.py` and CLI regression tests in `tests/test_review_tally.py` for TALLY-01 and TALLY-02. Run both and verify exact stdout and exit status.
- [x] 1.2 Add and run a copyable mixed-status example in `demo/README.md` with the expected count on its own line. Save the empty example for the agreed follow-up.
- [x] 1.3 Record TALLY-01 and TALLY-02 acceptance observations and check acceptance. Review code, contracts, evidence and knowledge. Run `python3 scripts/check.py`.
