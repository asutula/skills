# rex-pr-loop Specification

## Purpose

Let the current agent delegate a ready OpenSpec change in Rex and hand an independently reviewed GitHub PR back to the developer.

## Requirements

### Requirement: Isolate implementation
The orchestrator SHALL run the selected local OpenSpec change in a separate Git worktree in Rex. It SHALL use the agent configured for each role, defaulting each omitted role to Codex. Only an explicit publication request may start the live workflow.

#### Scenario: REX-01 Work from a local plan
- **WHEN** an operator starts a ready change with committed or uncommitted plan files
- **THEN** the selected coder gets HEAD plus that change's local files, excluding unrelated local edits, and the original checkout stays intact

#### Scenario: REX-02 Check before starting
- **WHEN** preview is requested or the plan is blocked or already complete
- **THEN** no worker starts and nothing is published

### Requirement: Discuss the PR
The coder SHALL supply the implementation and PR description. After publication the orchestrator SHALL run the configured spec and code quality reviewers independently and in parallel in Rex. Agent feedback and responses SHALL appear as role-labeled GitHub comments.

#### Scenario: REX-03 Revise the implementation
- **WHEN** either reviewer requests changes, including on a team using different agents
- **THEN** the coder receives both posted reviews and can push fixes and reply on the same PR before both reviewers reassess the new commit

#### Scenario: REX-04 Resolve a disagreement
- **WHEN** the coder answers a finding with evidence and no edits
- **THEN** both reviewers can reconsider the posted reply on the same commit

### Requirement: Hand off only a reviewed revision
The orchestrator SHALL report success only with both current reviewer sign-offs posted on the open PR at its verified head. It SHALL leave formal approval, merge and archival to the operator.

#### Scenario: REX-05 Return the review
- **WHEN** both reviewers approve in the same round and both sign-off comments are confirmed
- **THEN** report the open PR, commit and sign-off links for human review

#### Scenario: REX-06 Reject stale or missing evidence
- **WHEN** the PR head moves unexpectedly, the PR closes or a sign-off cannot be verified
- **THEN** stop without success even if older comments claim approval

#### Scenario: REX-07 Stop bounded work
- **WHEN** the round limit is exhausted, a worker fails, times out or returns invalid output, or publication fails
- **THEN** report the interruption and available recovery information without merging or claiming approval
