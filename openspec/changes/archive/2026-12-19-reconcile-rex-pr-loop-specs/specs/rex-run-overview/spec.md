## MODIFIED Requirements

### Requirement: Show one run overview
A live run SHALL keep four persistent panes (Overview, Coder, Spec and Quality) in one Overview tab, separate from the optional PR tab. Overview SHALL summarize activity and use native Rex status reports. Each worker turn SHALL run in a distinct detached Rex block with its own retrievable diagnostics.

#### Scenario: OBS-01 Follow more than one round
- **WHEN** a coder responds and both reviewers run again
- **THEN** the same four panes remain available and Overview shows the change, PR, revision, round, role starts and outcomes without displaying raw transcripts or opening tabs for individual turns

#### Scenario: OBS-02 Inspect a worker
- **WHEN** the operator needs a particular turn's raw output
- **THEN** the operator can use the role and turn to find the saved agent events and the Rex session and block IDs for capturing that turn’s terminal diagnostics
