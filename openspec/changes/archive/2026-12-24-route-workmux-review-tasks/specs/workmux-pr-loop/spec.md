# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
