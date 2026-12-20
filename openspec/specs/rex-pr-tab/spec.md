# rex-pr-tab Specification

## Purpose

Show a developer the review in tuicr beside the Rex activity dashboard throughout a PR run.

## Requirements

### Requirement: Keep review separate from Overview
Once the draft PR exists the runner SHALL request a second tab in that run's Rex session for tuicr and its exact PR URL, leaving Overview and focus unchanged. The launcher SHALL preserve user control of reloads and submissions. The existing view command SHALL be able to reopen a closed tab.

#### Scenario: TAB-01 Follow the PR
- **WHEN** a draft is published and the coder pushes another revision
- **THEN** one background PR tab is requested, the four Overview panes remain available and the runner sends no input to tuicr

#### Scenario: TAB-02 Reopen a closed tab
- **WHEN** the operator uses the saved view command with the tab open or after closing it
- **THEN** the existing viewer is reused when present and a closed viewer can be reopened in the same session

### Requirement: Keep the viewer optional
The runner SHALL verify reviews independently of tuicr availability and provide the PR link in Overview. The offline demo SHALL use a local sample instead of contacting GitHub.

#### Scenario: TAB-03 Continue without the viewer
- **WHEN** tuicr is missing, the tab cannot be created or the viewer exits
- **THEN** the loop can still finish with verified GitHub evidence and Overview retains the PR link

#### Scenario: TAB-04 Preview a local diff
- **WHEN** the offline demo runs with tuicr installed
- **THEN** its second tab shows an example diff without a remote PR or paid workers
