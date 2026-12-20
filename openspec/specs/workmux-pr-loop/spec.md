# workmux-pr-loop Specification

## Purpose

Let a calling agent coordinate a prompt through implementation and two independent reviews while a developer watches in Rex.

## Requirements

### Requirement: Visible workmux team
The skill SHALL launch a coder for the supplied prompt and provide a Rex view of workmux agent activity. It SHALL start two separate reviewers on the published revision once the PR exists.

#### Scenario: WMX-01 Watch the team
- **WHEN** the caller delegates a prompt and publishes the resulting change
- **THEN** the developer can see a session dashboard and visit the coder and both reviewers in their own tabs and worktrees

### Requirement: Review cycle
The caller SHALL publish targeted requests, obtain coder replies and send the resulting revision back to both reviewers. Human handoff requires both agents to approve the current PR revision and leaves the PR open.

#### Scenario: WMX-02 Review a fix
- **WHEN** one reviewer approves and one requests a change on a diff line
- **THEN** the coder receives the finding, replies on that thread and both reviewers inspect the updated revision before handoff

#### Scenario: WMX-03 Verify handoff
- **WHEN** both reviewers approve the same current revision, all agent threads are resolved and no checks are outstanding
- **THEN** the caller receives the open PR link, commit and two review links for human review

#### Scenario: WMX-04 Reject incomplete evidence
- **WHEN** feedback is missing, the PR moves during review or a reviewer has yet to approve
- **THEN** the skill withholds human handoff and identifies the outstanding step or discrepancy

### Requirement: Reviewer-owned GitHub threads
Only the reviewer who raised a finding SHALL decide whether to resolve it after checking the coder's reply and current revision. The caller SHALL publish those decisions in the original GitHub threads and verify resolution before archive or human handoff. Unrelated discussions remain untouched.

#### Scenario: WMX-13 Resolve individual findings
- **WHEN** a reviewer accepts one fix and still needs work on another
- **THEN** the caller resolves only the accepted thread on GitHub and returns the follow-up to the coder in the original open thread

#### Scenario: WMX-14 Require the original reviewer's decision
- **WHEN** a decision is missing, comes from the wrong reviewer or contradicts an approval
- **THEN** the caller rejects the result before posting reviews or resolving threads

#### Scenario: WMX-15 Confirm GitHub resolution
- **WHEN** an agent thread is missing, reopened or cannot be verified as resolved on GitHub
- **THEN** the caller withholds archive and ready status, including on resume, and reports the discrepancy

### Requirement: PR checks as coder feedback
The orchestrator SHALL inspect GitHub check runs and commit statuses for the current PR head and send failures to the coder alongside reviewer requests. Pending, failed or unverifiable checks SHALL prevent handoff. Skipped and neutral checks and a confirmed absence of reported checks do not block handoff.

#### Scenario: WMX-05 Fix a failing check
- **WHEN** a check fails with or without an inline review request
- **THEN** the coder gets the check name, outcome, available diagnostics and link alongside any requests, and a new revision goes through both reviewers and checks again

#### Scenario: WMX-06 Wait for CI
- **WHEN** both reviewers approve while checks are pending
- **THEN** the draft waits for results without reposting reviews and proceeds to handoff on success or to the coder on failure

#### Scenario: WMX-07 Verify the current results
- **WHEN** GitHub cannot confirm the reviewed commit's checks or a failure appears on a previously approved commit
- **THEN** the orchestrator withholds a ready result and reports the issue

### Requirement: Delegate an agreed OpenSpec plan
An optional OpenSpec run SHALL transfer the named local change to a new workmux branch, verify a separate proposal commit before cleaning up the source or starting implementation, and protect the agreed requirements during application. Ordinary prompt runs SHALL remain independent of OpenSpec.

#### Scenario: WMX-08 Transfer the pending proposal
- **WHEN** the developer selects an apply-ready local change with pending files
- **THEN** the first commit contains only that change, the coder starts there, and the original branch, unrelated edits, ignored files and other staged work stay in place

#### Scenario: WMX-09 Protect local work
- **WHEN** the selection is unsafe, the plan changes during transfer or the commit cannot be verified
- **THEN** the loop stops before removing unverified work or dispatching the coder

#### Scenario: WMX-10 Apply the agreed change
- **WHEN** the coder implements the named change
- **THEN** the orchestrator checks completion and applicable acceptance evidence against the agreed plan and withholds publication on drift or incomplete work

### Requirement: Archive in the reviewed PR
The orchestrator SHALL follow project archive instructions after the active change clears reviews and checks. It SHALL publish the archive and sync in the same PR and require renewed reviews and checks before human handoff.

#### Scenario: WMX-11 Review the archive
- **WHEN** both agents approve the implementation, checks clear and archive prerequisites pass
- **THEN** a separate archive commit goes to both reviewers and checks, and the PR remains a draft until the final revision clears them

#### Scenario: WMX-12 Handle archive blockers and feedback
- **WHEN** archive verification fails or a reviewer or check requests changes after archive
- **THEN** the loop withholds readiness, stops on verification errors, and returns actionable feedback to the coder with the active plan restored before repeating verification and archive

### Requirement: Name the orchestrator tab
When starting an OpenSpec implementation the skill SHALL name the calling agent's tab after the exact change. It SHALL leave unrelated tabs, the team session and plain prompt runs alone.

#### Scenario: WMX-16 Identify the caller
- **WHEN** the skill starts an OpenSpec change from an identified orchestrator tab
- **THEN** that tab receives the full change name without shortening or a run suffix, even when a different tab has focus

#### Scenario: WMX-17 Avoid guessing a tab
- **WHEN** a plain prompt runs or the caller's Rex pane cannot be identified reliably
- **THEN** the loop continues without renaming any Rex window by guesswork
