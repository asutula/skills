# rex-run-overview Specification

## Purpose

Give an operator one readable view of a multi-round PR run while retaining verifiable worker outcomes and diagnostics.

## Requirements

### Requirement: Show one run overview
A live run SHALL keep four persistent panes (Overview, Coder, Spec and Quality) in one Overview tab, separate from the optional PR tab. Overview SHALL summarize activity and use native Rex status reports. Each worker turn SHALL run in a distinct detached Rex block with its own retrievable diagnostics.

#### Scenario: OBS-01 Follow more than one round
- **WHEN** a coder responds and both reviewers run again
- **THEN** the same four panes remain available and Overview shows the change, PR, revision, round, role starts and outcomes without displaying raw transcripts or opening tabs for individual turns

#### Scenario: OBS-02 Inspect a worker
- **WHEN** the operator needs a particular turn's raw output
- **THEN** the operator can use the role and turn to find the saved agent events and the Rex session and block IDs for capturing that turn’s terminal diagnostics

### Requirement: Require evidence of completion
The orchestrator SHALL require a confirmed successful Rex worker exit and a valid role result. Progress messages and terminal text SHALL have no authority over completion. The overview SHALL report the final state only after the corresponding checks.

#### Scenario: OBS-03 Resolve a missing wait response
- **WHEN** Rex fails to return a child exit payload
- **THEN** the runner checks the same block's process state and accepts a valid result only with a confirmed successful exit, without relaunching the worker

#### Scenario: OBS-04 Stop on failure or uncertainty
- **WHEN** a worker fails, is still running at the deadline, has an unknown exit, or supplies an invalid or blocked result
- **THEN** the run reports the affected turn and stops without declaring success even if a progress report claimed completion

#### Scenario: OBS-05 Report verified handoff
- **WHEN** two approvals, their comments, the PR and its remote revision have all been verified
- **THEN** Overview reports completion with the PR, commit and sign-off links, while unsuccessful verification reports a stop instead
