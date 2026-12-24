# Spec Delta

## MODIFIED Requirements

### Requirement: Visible workmux team
The skill SHALL launch a coder for the supplied prompt and provide a Rex view of workmux agent activity. It SHALL start three separate reviewers for behavior, failure and engineering on the published revision once the PR exists.

#### Scenario: WMX-01 Watch the team
- **WHEN** the caller delegates a prompt and publishes the resulting change
- **THEN** the developer can see a session dashboard and visit the coder and all three reviewers in their own tabs and worktrees

### Requirement: Review cycle
The caller SHALL publish targeted requests, obtain coder replies and send the resulting revision back to all three reviewers. Human handoff requires all three reviewers to approve the current PR revision and leaves the PR open.

#### Scenario: WMX-02 Review a fix
- **WHEN** two reviewers approve and one requests a change on a diff line
- **THEN** the coder receives the finding, replies on that thread and all three reviewers inspect the updated revision before handoff

#### Scenario: WMX-03 Verify handoff
- **WHEN** all three reviewers approve the same current revision, all agent threads are resolved and no checks are outstanding
- **THEN** the caller receives the open PR link, commit and three review links for human review

#### Scenario: WMX-04 Reject incomplete evidence
- **WHEN** feedback is missing, the PR moves during review or a reviewer has yet to approve
- **THEN** the skill withholds human handoff and identifies the outstanding step or discrepancy

### Requirement: PR checks as coder feedback
The orchestrator SHALL inspect GitHub check runs and commit statuses for the current PR head and send failures to the coder alongside reviewer requests. Pending, failed or unverifiable checks SHALL prevent handoff. Skipped and neutral checks and a confirmed absence of reported checks do not block handoff.

#### Scenario: WMX-05 Fix a failing check
- **WHEN** a check fails with or without an inline review request
- **THEN** the coder gets the check name, outcome, available diagnostics and link alongside any requests, and a new revision goes through all three reviewers and checks again

#### Scenario: WMX-06 Wait for CI
- **WHEN** all three reviewers approve while checks are pending
- **THEN** the draft waits for results without reposting reviews and proceeds to handoff on success or to the coder on failure

#### Scenario: WMX-07 Verify the current results
- **WHEN** GitHub cannot confirm the reviewed commit's checks or a failure appears on a previously approved commit
- **THEN** the orchestrator withholds a ready result and reports the issue

### Requirement: Archive in the reviewed PR
The orchestrator SHALL follow project archive instructions after the active change clears reviews and checks. It SHALL publish the archive and sync in the same PR and require renewed reviews and checks before human handoff.

#### Scenario: WMX-11 Review the archive
- **WHEN** all three reviewers approve the implementation, checks clear and archive prerequisites pass
- **THEN** a separate archive commit goes to all three reviewers and checks, and the PR remains a draft until the final revision clears them

#### Scenario: WMX-12 Handle archive blockers and feedback
- **WHEN** archive verification fails or a reviewer or check requests changes after archive
- **THEN** the loop withholds readiness, stops on verification errors, and returns actionable feedback to the coder with the active plan restored before repeating verification and archive

## ADDED Requirements

### Requirement: Engineering review
The engineering reviewer SHALL inspect the affected project's architecture, tooling, code decisions, relevant knowledge and established patterns for correctness and maintainability. Each verdict SHALL identify sources and their application to the change for the orchestrator. Only documented violations or demonstrable engineering defects may block approval.

#### Scenario: WMX-18 Show the basis for review
- **WHEN** an engineering reviewer submits a verdict
- **THEN** the orchestrator can inspect the sources and assessment, withholds publication if evidence is absent, and keeps private notes off GitHub

#### Scenario: WMX-19 Follow an engineering finding
- **WHEN** the engineering reviewer identifies a documented violation or concrete defect
- **THEN** the coder receives the inline finding, replies in the same thread and the engineering reviewer decides its resolution on re-review

#### Scenario: WMX-20 Keep preferences advisory
- **WHEN** project guidance is sparse or the reviewer merely prefers another style
- **THEN** the reviewer can use local implementation evidence and any preference remains advisory without creating or prolonging a blocking thread
