# Spec Delta

## MODIFIED Requirements

### Requirement: Archive in the reviewed PR
After reviews and checks clear, the orchestrator SHALL follow project archive instructions. After archive and applicable spec sync, before commit, it SHALL run `python3 .starter/check.py` in Starter projects and then all applicable project checks in the coder checkout. It SHALL never use `scripts/check.py`. Only a verified archive may be published in the same PR. It SHALL require renewed reviews and checks before human handoff.

#### Scenario: WMX-11 Review the archive
- **WHEN** all three reviewers approve the implementation, checks clear and archive prerequisites pass
- **THEN** a separate archive commit goes to all three reviewers and checks, and the PR remains a draft until the final revision clears them

#### Scenario: WMX-12 Handle archive blockers and feedback
- **WHEN** archive verification fails or a reviewer or check requests changes after archive
- **THEN** the loop withholds readiness, stops on verification errors, and returns actionable feedback to the coder with the active plan restored before repeating verification and archive

#### Scenario: WMX-26 Select the target project's checks
- **WHEN** the caller advances a Starter archive without selecting the required project commands or explicitly declaring that none apply, or supplies conflicting or invalid selections
- **THEN** the runner explains how to correct the selection before mutating the archive and never derives executable commands from prose

#### Scenario: WMX-27 Check the synced tree in order
- **WHEN** the reviewed Starter project requires application checks and the caller supplies their argument lists in order
- **THEN** the shared check sees the archived plan and synced specs first, every selected command runs in order on that checkout before commit, and only success allows publication even if a legacy runner exists

#### Scenario: WMX-28 Stop on a broken Starter installation
- **WHEN** a Starter checkout has no shared runner or that runner cannot complete successfully
- **THEN** the runner identifies the missing or failed shared check, skips project checks, preserves HEAD and staged review work, and withholds the archive commit, push and readiness

#### Scenario: WMX-29 Stop on a project failure
- **WHEN** the shared check passes but a selected command is unavailable, fails or times out
- **THEN** the runner identifies the failed check, skips remaining commands and leaves the uncommitted archive and staged review work available for inspection with HEAD and the draft unchanged

#### Scenario: WMX-30 Respect the target's toolchain
- **WHEN** a Starter target has no applicable application checks and the caller explicitly says so
- **THEN** the shared check still gates the archive and no package manager or project test registry is required

#### Scenario: WMX-31 Preserve ordinary OpenSpec projects
- **WHEN** a project uses OpenSpec without Starter, even if an unrelated Copier configuration or legacy script exists
- **THEN** its archive follows project instructions and runs any explicitly supplied checks without requiring Starter, a check selection or a default application command
