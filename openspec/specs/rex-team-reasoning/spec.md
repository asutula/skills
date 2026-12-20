# rex-team-reasoning Specification

## Purpose

Let operators request a model and reasoning level for each Rex PR worker and check those choices before a run.

## Requirements

### Requirement: Preview model and reasoning choices per role
The runner SHALL accept an optional native `reasoning` string beside the existing `model` in each explicit `--team` role table. Offline preview SHALL show each role’s agent and any requested overrides, leaving omitted fields absent. Each declared role still requires `agent`. Omitted roles retain Codex without overrides.

#### Scenario: TEAM-01 Preview a mixed team
- **WHEN** the coder specifies a model and reasoning, the spec reviewer requests only reasoning with Codex and the quality reviewer selects only a model with Claude
- **THEN** preview shows those distinct requests under the correct roles without launching agents, reading provider defaults or contacting a service

#### Scenario: TEAM-02 Preserve existing configurations
- **WHEN** a run omits the team file, leaves out a role or uses a previously valid team without a separate reasoning field
- **THEN** the runner retains the existing model arguments, including inline variants, and adds no reasoning override

### Requirement: Reject ambiguous or malformed requests before launch
The runner SHALL reject malformed reasoning values and known conflicts in preview and publication before creating a worktree, contacting GitHub or starting workers. Errors SHALL identify the role and setting. Claude and Pi use their documented level sets. Codex efforts and OpenCode variants accept model-specific identifiers. OpenCode requires an explicit provider/model when reasoning is set.

#### Scenario: TEAM-03 Reject invalid values
- **WHEN** a role supplies a non-string, empty, whitespace-containing, control-containing or option-like reasoning value, an invalid fixed level, or an unknown role key
- **THEN** both invocation modes reject that role with an actionable configuration error

#### Scenario: TEAM-04 Avoid two sources of reasoning
- **WHEN** an OpenCode role supplies reasoning without a provider/model or alongside a model with an inline variant, or Pi combines reasoning with a recognized inline thinking suffix
- **THEN** the runner explains how to supply one unambiguous selection and stops before launch

### Requirement: Apply each selection throughout the review
Every worker turn SHALL use the chosen role’s settings through its CLI’s native model and reasoning controls. The runner SHALL preserve reviewer restrictions and record the requested settings per turn. If the CLI reports a failure, the runner SHALL stop without silently substituting a model, lowering effort or retrying with defaults.

#### Scenario: TEAM-05 Use native controls
- **WHEN** reasoning is set for Codex, Claude Code, Pi or OpenCode
- **THEN** the corresponding launch uses a `model_reasoning_effort` config override, `--effort`, `--thinking` or a single `--model provider/model#variant` argument respectively, with no invented model selection

#### Scenario: TEAM-06 Keep roles isolated across rounds
- **WHEN** a mixed team reviews a revision and then reassesses a coder fix
- **THEN** each turn’s launch and saved `agent.json` agree with that role’s preview, including different efforts for the same model, and each reviewer retains its read-only permissions

#### Scenario: TEAM-07 Surface a rejected selection
- **WHEN** a worker CLI rejects a requested combination at runtime
- **THEN** the run reports the failed role and stops before publishing that turn’s result, with no automatic fallback or successful handoff
