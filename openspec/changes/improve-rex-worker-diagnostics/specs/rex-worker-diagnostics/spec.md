## Purpose

Help developers following a Rex review understand tool outcomes and reduce repeated worker setup failures while preserving reliable handoff decisions.

## ADDED Requirements

### Requirement: Identify the operation and its outcome
For Codex, Claude Code, OpenCode and Pi, a role pane SHALL retain a recognizable, safe operation label with the tool result when the event or a matching call in the same turn supplies it. It SHALL distinguish success, failure and evidence of interruption without inferring intent or the outcome of the whole turn.

#### Scenario: DIAG-01 Match interleaved results
- **WHEN** a worker starts a test and a file search, then reports their results in reverse order
- **THEN** each outcome appears beside its own operation, including when the provider sends multiple results in one event

#### Scenario: DIAG-02 Handle missing context
- **WHEN** a result lacks a known operation and a matching call ID, or an ID is reused in another turn
- **THEN** the pane uses a generic operation with the available outcome and never borrows an unrelated label

#### Scenario: DIAG-03 Distinguish interruptions
- **WHEN** one command ends with a SIGINT termination report and exit 1, another ends with only a terminal `^C` marker and exit 1, and a third exits 1 without interrupt evidence
- **THEN** the pane labels the first interrupted, the second possibly interrupted and the third failed, without calling any shutdown intentional

#### Scenario: DIAG-04 Show a failed operation and its retry
- **WHEN** a test summary reports two failures and a later invocation reports success
- **THEN** the history retains both outcomes with the test operation and the reported count, and a command with no reliable summary falls back to its reported outcome and available exit code

### Requirement: Keep diagnostic text private by default
The runner SHALL use bounded, single-line labels from recognized categories and validated values for tool outcomes. Raw commands, arguments, output, credentials, private paths, reasoning text and terminal controls SHALL stay out of these labels, Rex status messages and GitHub feedback. Existing private diagnostics SHALL remain available.

#### Scenario: DIAG-05 Explain common errors safely
- **WHEN** tool results report a missing `mise` or `openspec` executable, an OKF concept lookup miss, a permission denial or a timeout
- **THEN** the pane names the applicable operation and category without copying the error text

#### Scenario: DIAG-06 Resist misleading output
- **WHEN** events contain a secret, terminal control sequence, oversized text, malformed data or a passing reference to SIGINT in test output
- **THEN** the pane continues processing, exposes no raw payload in scrollback or status, and neither infers interruption from that reference nor lets output set a terminal state

### Requirement: Help workers use available project tools
The runner SHALL make available, permitted project commands discoverable to shell-capable workers even if a worker shell resets PATH. It SHALL preserve role restrictions and existing environment filtering. When project guidance calls for OKF, workers SHALL receive instructions to reuse the returned concept ID exactly.

#### Scenario: DIAG-07 Resolve tools across the worker launch
- **WHEN** the runner can resolve `mise` and `openspec` in nonstandard locations and a worker shell drops those directories from PATH
- **THEN** the worker can run both tools in its worktree through the supplied setup without assuming machine-specific paths or editing the operator’s shell configuration

#### Scenario: DIAG-08 Respect unavailable tools and access limits
- **WHEN** an optional tool is absent, the sandbox denies an operation or a reviewer has no shell
- **THEN** the runner keeps existing permission and prerequisite checks, grants no extra execution rights and does not turn missing optional tools into new prerequisites

#### Scenario: DIAG-09 Use the OKF search result
- **WHEN** a project-scoped OKF search returns a bare concept ID such as `shared/repository-checks`
- **THEN** the worker guidance directs the agent to pass that ID unchanged to `okf_show`, keeping `scope=project` on the search and adding no `project:` prefix

### Requirement: Keep completion independent of the activity display
Diagnostic events SHALL remain informational. Only the existing Rex exit, structured worker result, discussion, GitHub checks and revision verification rules SHALL govern progress and handoff.

#### Scenario: DIAG-10 Verify the turn independently
- **WHEN** a tool fails inside a successful, valid worker turn, or a tool succeeds before an unconfirmed exit, failed worker, blocked response or invalid result
- **THEN** the first turn can proceed through the usual checks and the second stops without acting on its result, regardless of the pane text
