# Disposable Rex review tally

## Why

Exercise the review loop with a tiny local utility that shows a developer how many review findings remain open.

## What Changes

- Add `demo-review-tally`, a standalone Python example that counts open and resolved entries from a discussion snapshot.

## Impact

This is a disposable demonstration of `rex/review-threads` and `rex/agent-reviews`. Keep the work in the demo script, its tests, example documentation and this change. Leave the skill, shared checks and other plans alone. Use fictional data only. The PR should be clearly labeled as a demo to leave unmerged.

## Planned review exercise

The project owner requested one visible round trip with real reviewer feedback. Separate the initial example and a follow-up documentation improvement.

- The initial coder delivers the working script, tests for both scenarios, and only the mixed-status example in `demo/README.md`. Leave the empty example for a follow-up in response to review.
- On first review, the Spec reviewer should raise one actionable single-line finding on the mixed example's output in `demo/README.md` (RIGHT side). Ask for an empty findings example showing its input and expected output beside the first example. Identify it as the planned documentation improvement, not a defect. Use request_changes while the improvement is outstanding.
- The coder should add the example, check it and reply on that finding. The Spec reviewer should verify the new example before deciding whether to resolve. Do not repeat the exercise after it is addressed.
- Both reviewers should independently assess the actual work and raise any real concerns. The Quality reviewer has no scripted request. No approval is predetermined.
