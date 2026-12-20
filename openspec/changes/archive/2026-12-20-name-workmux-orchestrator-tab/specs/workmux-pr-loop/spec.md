# Spec Delta

## ADDED Requirements

### Requirement: Name the orchestrator tab
When starting an OpenSpec implementation the skill SHALL name the calling agent's tab after the exact change. It SHALL leave unrelated tabs, the team session and plain prompt runs alone.

#### Scenario: WMX-16 Identify the caller
- **WHEN** the skill starts an OpenSpec change from an identified orchestrator tab
- **THEN** that tab receives the full change name without shortening or a run suffix, even when a different tab has focus

#### Scenario: WMX-17 Avoid guessing a tab
- **WHEN** a plain prompt runs or the caller's Rex pane cannot be identified reliably
- **THEN** the loop continues without renaming any Rex window by guesswork
