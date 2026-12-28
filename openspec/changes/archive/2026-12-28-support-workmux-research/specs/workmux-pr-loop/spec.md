# Spec Delta

## ADDED Requirements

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
- **THEN** the runner stops before publication, and other schemas gain no permission to edit outcomes or add findings
