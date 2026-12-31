# workmux-pr-loop Specification

## Purpose

Let a calling agent coordinate a prompt through implementation and independent reviews while a developer watches in Rex.

## Requirements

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
- **THEN** the coder gets the check name, outcome, available diagnostics and link alongside any requests, and a new revision goes through all three reviewers and checks again

#### Scenario: WMX-06 Wait for CI
- **WHEN** all three reviewers approve while checks are pending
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
- **THEN** the orchestrator checks completion and applicable acceptance evidence against the agreed plan and withholds publication on drift or incomplete work except for the independent review portions assigned to the review team

### Requirement: Archive in the reviewed PR
After reviews and checks clear, the orchestrator SHALL follow project archive instructions. After archive and applicable spec sync, before commit, it SHALL run `python3 .starter/check.py` in Starter projects and then all applicable project checks in the coder checkout. It SHALL never use `scripts/check.py`. Only a verified archive may be published in the same PR. It SHALL require renewed reviews and checks before human handoff.

#### Scenario: WMX-11 Review the archive
- **WHEN** all three reviewers approve the implementation, checks clear and archive prerequisites pass
- **THEN** a separate archive commit goes to all three reviewers and checks, and the PR remains a draft until the final revision clears them

#### Scenario: WMX-12 Handle archive blockers and feedback
- **WHEN** archive verification fails or a reviewer or check requests changes after archive
- **THEN** the loop withholds readiness, stops on verification errors, and returns actionable feedback to the coder with the active plan restored before repeating verification and archive

#### Scenario: WMX-26 Select the target project's checks
- **WHEN** the caller advances a Starter archive without selecting the required project commands or explicitly declaring that none apply, or supplies conflicting or invalid selections
- **THEN** the runner explains how to correct the selection before mutating the archive and never derives executable commands from prose

#### Scenario: WMX-27 Check the synced tree in order
- **WHEN** the reviewed Starter project requires application checks and the caller supplies their argument lists in order
- **THEN** the shared check sees the archived plan and synced specs first, every selected command runs in order on that checkout before commit, and only success allows publication even if a legacy runner exists

#### Scenario: WMX-28 Stop on a broken Starter installation
- **WHEN** a Starter checkout has no shared runner or that runner cannot complete successfully
- **THEN** the runner identifies the missing or failed shared check, skips project checks, preserves HEAD and staged review work, and withholds the archive commit, push and readiness

#### Scenario: WMX-29 Stop on a project failure
- **WHEN** the shared check passes but a selected command is unavailable, fails or times out
- **THEN** the runner identifies the failed check, skips remaining commands and leaves the uncommitted archive and staged review work available for inspection with HEAD and the draft unchanged

#### Scenario: WMX-30 Respect the target's toolchain
- **WHEN** a Starter target has no applicable application checks and the caller explicitly says so
- **THEN** the shared check still gates the archive and no package manager or project test registry is required

#### Scenario: WMX-31 Preserve ordinary OpenSpec projects
- **WHEN** a project uses OpenSpec without Starter, even if an unrelated Copier configuration or legacy script exists
- **THEN** its archive follows project instructions and runs any explicitly supplied checks without requiring Starter, a check selection or a default application command

### Requirement: Name the orchestrator tab
When starting an OpenSpec implementation the skill SHALL name the calling agent's tab after the exact change. It SHALL leave unrelated tabs, the team session and plain prompt runs alone.

#### Scenario: WMX-16 Identify the caller
- **WHEN** the skill starts an OpenSpec change from an identified orchestrator tab
- **THEN** that tab receives the full change name without shortening or a run suffix, even when a different tab has focus

#### Scenario: WMX-17 Avoid guessing a tab
- **WHEN** a plain prompt runs or the caller's Rex pane cannot be identified reliably
- **THEN** the loop continues without renaming any Rex window by guesswork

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

### Requirement: Independent OpenSpec review tasks
The orchestrator SHALL assign independent review obligations to existing workmux reviewers. Workers SHALL remain unable to delegate under the assignment. Only the assigned review can wait until the draft. The orchestrator SHALL verify private evidence from each owner and complete the checklist before archive.

#### Scenario: WMX-21 Separate implementation and review
- **WHEN** the plan combines tests and a dedicated engineering trace in one task
- **THEN** the coder supplies evidence for the tests and leaves that task open, and the engineering reviewer receives the trace on the draft without any nested delegation

#### Scenario: WMX-22 Protect the draft gate
- **WHEN** an assignment is invalid, an assigned task is prematurely checked, another task remains open or the coder omits their evidence
- **THEN** the runner stops before publishing the draft

#### Scenario: WMX-23 Require independent evidence
- **WHEN** a reviewer submits a result for a revision with assigned obligations
- **THEN** only current evidence from the assigned reviewer counts, missing evidence prevents publication of reviews and private evidence stays off GitHub

#### Scenario: WMX-24 Complete the reviewed checklist
- **WHEN** the reviews, agent threads and checks clear
- **THEN** only assigned checkboxes are completed before archive validation, the archive contains the completed plan, and all three reviewers check the archive with fresh evidence

#### Scenario: WMX-25 Revisit a review after feedback
- **WHEN** feedback or failing checks return the change to implementation, including after archive
- **THEN** assigned tasks remain or become open and require fresh evidence before completion

### Requirement: Research evidence
For the OpenSpec `research` schema the runner SHALL accept a final `## Outcome` in `tasks.md` using the Starter research format and optional regular `findings.md` beside it. The original question, purpose, task definitions and other plan files SHALL remain protected. The same review, CI and archive gates apply.

#### Scenario: WMX-32 Review and archive research
- **WHEN** the coder completes the agreed investigation and records OKF concept IDs with supporting findings
- **THEN** the draft proceeds to all three reviewers and checks, and the reviewed outcome and findings travel together through archive and renewed review

#### Scenario: WMX-33 Retain no finding
- **WHEN** the coder completes research and gives a reason in the outcome for retaining nothing
- **THEN** the runner permits publication without a findings file or new knowledge entry

#### Scenario: WMX-34 Protect the research plan
- **WHEN** the outcome is missing or malformed, plan text or tasks change, or unrelated OpenSpec files accompany the evidence
- **THEN** the runner stops before publication, and other schemas gain no permission to edit outcomes

### Requirement: Reviewed Starter workflow changes
For all three Starter presets the orchestrator SHALL review changed instructions and their effect on completed and pending work with the developer before recording any review. The runner SHALL accept only complete review records appended to the selected change's existing `workflow.jsonl` with the original history intact and a passing `python3 openspec/workflow.py check <name>`. Neither workers nor the runner may acknowledge drift automatically.

#### Scenario: WMX-35 Resume after a reviewed instruction edit
- **WHEN** a planned edit to `AGENTS.md` causes workflow drift during implementation
- **THEN** the coder pauses, the orchestrator obtains the developer's review, records it with Starter's `workflow.py review` in the coder checkout, reruns the check and resumes the same plan on success

#### Scenario: WMX-36 Withhold publication without review
- **WHEN** the developer has yet to review the impact, a worker supplies an unconfirmed entry, the recorded inputs are stale or Starter's check is unavailable or fails
- **THEN** the orchestrator identifies the unresolved review or validation step and withholds publication and archive even if the checklist is complete

#### Scenario: WMX-37 Preserve earlier reviews across revisions
- **WHEN** a later revision appends another review after a further instruction change
- **THEN** the runner accepts the reviewed append only if the proposal baseline and all previously published entries remain byte-for-byte intact, including after reopening an archive

#### Scenario: WMX-38 Reject a damaged or unrelated record
- **WHEN** the log is created in place of a missing baseline, rewritten, truncated, deleted, linked, changed in another change or extended with any malformed entry or blank reviewer or impact note
- **THEN** the runner stops before publication or archive even if the last entry matches current inputs

### Requirement: Supporting findings in Starter changes
The runner SHALL allow optional supporting evidence in a regular, non-executable `findings.md` directly beside the selected Starter change's `tasks.md` for behavioral, maintenance and research work. Findings SHALL preserve the agreed plan and all applicable acceptance, review, CI and archive checks. Other projects retain their existing permissions.

#### Scenario: WMX-39 Publish behavioral findings with a workflow review
- **WHEN** a behavioral change includes findings, valid acceptance evidence and a reviewed workflow append for an agreed instruction edit
- **THEN** the draft proceeds through all three reviewers and CI, the archive preserves the reviewed findings and workflow history, and the archived revision requires fresh reviews and checks before handoff

#### Scenario: WMX-40 Revise maintenance findings
- **WHEN** a maintenance change adds findings and the coder updates them after review feedback
- **THEN** each revision can proceed through normal verification without a research outcome or a workflow entry for unchanged instructions

#### Scenario: WMX-41 Preserve the boundaries of evidence
- **WHEN** findings accompany a changed task definition, proposal, spec delta, missing required acceptance evidence or an unauthorized change to another plan file, or the findings path is nested, linked, executable or belongs to another change
- **THEN** the runner rejects the revision before publication or archive

#### Scenario: WMX-42 Keep existing project behavior
- **WHEN** the target uses ordinary OpenSpec without Starter or the caller supplies a plain prompt
- **THEN** the runner grants no new file permissions, requires no Starter review log and keeps plain prompts independent of OpenSpec
