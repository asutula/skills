# rex-agent-activity Specification

## Purpose

Let a developer follow a mixed team of headless agents over time in one Rex tab and trust the separate publication checks.

## Requirements

### Requirement: Select workers per role
The runner SHALL accept Codex, Claude Code, OpenCode or Pi and an optional model per role, default each role to Codex, preview the selections without starting workers, and check selected executables before publication. It SHALL retain the isolated worktree and limit reviewer tools to read-only access.

#### Scenario: ACT-01 Select a mixed team
- **WHEN** the operator previews a team and then requests publication
- **THEN** preview shows each selection and the run uses it consistently across turns, with missing or invalid choices rejected before launch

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

### Requirement: Verify worker results independently
Each turn SHALL require successful process exit and a valid final result for its role before the orchestrator may act. Display output SHALL have no authority over publication, finding resolution or completion.

#### Scenario: ACT-05 Reject misleading progress
- **WHEN** an agent emits apparent success but exits unsuccessfully, returns a failed final event or lacks a valid final result
- **THEN** the runner stops without acting on that turn and preserves the run for inspection

#### Scenario: ACT-06 Handle a mixed review
- **WHEN** the selected agents complete a revision and review
- **THEN** the orchestrator verifies the same role replies, resolutions and current-head GitHub sign-offs required for a Codex-only run
