# Spec Delta

## MODIFIED Requirements

### Requirement: Show agent activity
The runner SHALL display Overview, Coder, Spec and Quality as persistent panes in one tab. Role panes SHALL display a concise scrolling history, elapsed time, current activity and native Rex status, with raw diagnostics available separately. Only explicit events may indicate thinking or a need for user input. The panes and demo SHALL identify Starter v3 verification as a contracts and knowledge check.

#### Scenario: ACT-02 Follow a revision
- **WHEN** a coder responds and reviewers reassess the revision
- **THEN** the same four panes remain in the same tab with the role histories intact, and each worker turn retains its own diagnostics

#### Scenario: ACT-03 Interpret the stream
- **WHEN** supported agents report activity such as a tool call, file change, retry or thinking phase
- **THEN** the corresponding pane shows the reported activity without raw arguments, reasoning text or terminal controls, and silence reports time since activity without guessing why

#### Scenario: ACT-04 Observe locally
- **WHEN** the operator starts the sample demonstration
- **THEN** simulated role activity appears in the Rex layout without launching paid workers or writing to GitHub

#### Scenario: ACT-07 Distinguish shared checks from application tests
- **WHEN** a worker or the local demo reports running `python3 .starter/check.py`
- **THEN** the pane identifies contracts and knowledge verification without exposing arguments or implying application success, and the retired runner receives no special Starter label
