# rex-review-threads Specification

## Purpose

Keep the full discussion of each agent finding visible on GitHub across revisions and verify closure before human handoff.

## Requirements

### Requirement: Discuss findings in context
A published run SHALL open a draft pull request. Reviewers SHALL be able to raise independent, role-labeled findings with a stable identity and a reviewed commit at any of four scopes. Replies SHALL identify the same finding.

#### Scenario: THR-01 Review a line, range or file
- **WHEN** a reviewer identifies a line on either side of the diff, a contiguous range on one side or an entire changed file
- **THEN** GitHub receives a native review comment for that target and the coder responds in its thread

#### Scenario: THR-02 Discuss the PR as a whole
- **WHEN** a finding applies to the entire change
- **THEN** the runner posts a top-level PR comment, links subsequent comments back to it and records the finding's current status without an artificial file anchor

#### Scenario: THR-03 Reconsider each finding
- **WHEN** the coder replies with a fix or evidence for disagreement
- **THEN** the originating reviewer can keep the finding open or explicitly resolve it with an explanation and only the runner resolves its corresponding native GitHub thread

### Requirement: Verify the handoff
The runner SHALL verify the discussion, current revision and both reviewer decisions before marking the PR ready. It SHALL preserve recovery information and fail closed on ambiguous state.

#### Scenario: THR-04 Reject invalid feedback
- **WHEN** a target is malformed, an answer is missing or duplicated, or a role tries to close someone else's finding or approve with outstanding findings
- **THEN** the runner stops before applying that invalid decision

#### Scenario: THR-05 Reconcile GitHub state
- **WHEN** a thread becomes outdated, goes missing, changes unexpectedly, is reopened or has unverified replies or resolution
- **THEN** outdated alone never resolves it, inconsistent or unverifiable state prevents handoff and the runner leaves unrelated conversations alone

#### Scenario: THR-06 Deliver verified results
- **WHEN** every run finding is confirmed closed and both reviewers sign off at the current verified head
- **THEN** the runner marks the draft ready, rechecks the PR and remote revision and returns both comment links without merging

### Requirement: Observe discussions on demand
Overview SHALL show the status of agent findings and offer a command to reopen tuicr in a separate PR tab in the run’s Rex session. Viewing the PR SHALL be optional and independent of the automation.

#### Scenario: THR-07 Inspect the review
- **WHEN** the developer inspects the draft in tuicr and closes the PR tab
- **THEN** Overview remains available, the review loop continues independently and the developer can reopen the same PR in that session without the launcher submitting a review
