# rex-hosted-ci Specification

## Purpose

Allow hosted verification to run on a draft PR while preserving strict OpenSpec completion and independent review before handoff.

## Requirements

### Requirement: Separate draft eligibility from completion
The runner SHALL accept `awaiting_ci` from a coder only when the original open tasks marked `[hosted-ci]` are the only unfinished work. The runner SHALL reject blocked workers, invalid plans, altered deferrals and premature completion.

#### Scenario: HCI-01 Publish a draft
- **WHEN** the coder completes local work and leaves only predeclared hosted checks for the runner
- **THEN** preview identifies the deferred work and the runner can publish a draft with those boxes still open

#### Scenario: HCI-02 Refuse unsafe deferral
- **WHEN** the coder changes the plan to defer new work, leaves ordinary tasks open, checks hosted boxes, reports the wrong outcome or returns blocked
- **THEN** the runner stops before pushing those changes

### Requirement: Check GitHub for the reviewed revision
The runner SHALL monitor required GitHub status checks on each revision concurrently with independent reviews and show progress in Overview. With a marked task and no required checks it SHALL require successful reported checks. It SHALL stop on unverifiable results or expiry of a bounded wait.

#### Scenario: HCI-03 Required checks by default
- **WHEN** a plan has no marker
- **THEN** required checks still gate readiness while a repository without required checks can proceed

#### Scenario: HCI-04 Missing or stale checks
- **WHEN** expected checks never run on drafts, are skipped, stay pending, disappear, refer to a different revision or cannot be read
- **THEN** the runner explains the interruption without claiming a successful handoff

#### Scenario: HCI-05 Return actionable failures
- **WHEN** a check fails while the reviewers assess a draft
- **THEN** the coder receives failure details and available diagnostics alongside review feedback and fixes are reassessed on the same PR within the round limit

### Requirement: Record evidence once and verify again
The runner SHALL complete deferred tasks only after passing CI, recording evidence for the tested revision. It SHALL require all tasks done, resolved findings, two confirmed sign-offs and fresh passing checks on the final revision before handoff.

#### Scenario: HCI-06 Recheck the evidence commit
- **WHEN** the orchestrator records passing checks and pushes a checklist update
- **THEN** CI and both reviewers evaluate the new head and final evidence is reported without another checklist commit

#### Scenario: HCI-07 Reject invalidated handoff
- **WHEN** a check changes during promotion, tasks become incomplete or the review budget expires
- **THEN** the runner cannot report success on stale evidence
