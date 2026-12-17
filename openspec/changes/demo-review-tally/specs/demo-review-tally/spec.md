## Purpose

Let a developer count outstanding findings from a local review snapshot without printing any comment bodies.

## ADDED Requirements

### Requirement: Count review findings
For valid snapshots with a findings object keyed by ID and statuses of open or resolved, `python3 demo/review_tally.py` SHALL read one JSON object from stdin, print one count line and exit successfully. Ignore other fields. Invalid input handling is outside this demo.

#### Scenario: TALLY-01 Mixed findings
- **WHEN** the snapshot contains two open findings and one resolved finding, with any comments or approvals
- **THEN** the only output is `2 open, 1 resolved` followed by a newline

#### Scenario: TALLY-02 Empty findings
- **WHEN** the snapshot has an empty findings object
- **THEN** the only output is `0 open, 0 resolved` followed by a newline
