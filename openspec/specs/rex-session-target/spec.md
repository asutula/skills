# rex-session-target Specification

## Purpose

Keep review activity beside the orchestrator and preserve independent controls and results for each run.

## Requirements

### Requirement: Choose the destination explicitly
The skill SHALL pass the orchestrator's full Rex session ID when reliably known. The runner and demo SHALL accept that ID or a request for a dedicated session. They SHALL leave unrelated tabs alone and avoid guessing from focus or inherited pane state.

#### Scenario: SES-01 Known orchestrator session
- **WHEN** a run or demo targets an existing session with an active tab and tuicr available
- **THEN** the four-pane Overview and PR or sample viewer open in that session and the active tab, focused pane and existing layout stay unchanged

#### Scenario: SES-02 Unknown or isolated destination
- **WHEN** the orchestrator cannot identify its session or the caller requests isolation
- **THEN** the run creates a dedicated session even if the environment points at another pane

#### Scenario: SES-03 Unavailable target
- **WHEN** a caller supplies a malformed, mismatched or unavailable session ID
- **THEN** launch stops before starting workers or publishing, without creating a replacement session

#### Scenario: SES-04 Preview destination
- **WHEN** the caller previews a plan
- **THEN** the preview identifies the requested destination without opening tabs, starting workers or writing to GitHub

### Requirement: Isolate runs in one session
Runs sharing a session SHALL keep independent worker results, diagnostics and review tabs even if role names, change names or PR numbers repeat.

#### Scenario: SES-05 Concurrent runs
- **WHEN** two runs with matching turn labels and PR numbers share a session
- **THEN** their tabs are distinguishable, worker and viewer IDs are distinct, and commands for diagnostics and reopening a viewer target the intended run
