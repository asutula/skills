# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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
