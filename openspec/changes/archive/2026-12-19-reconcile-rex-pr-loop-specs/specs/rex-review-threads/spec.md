## MODIFIED Requirements

### Requirement: Observe discussions on demand
Overview SHALL show the status of agent findings and offer a command to reopen tuicr in a separate PR tab in the run’s Rex session. Viewing the PR SHALL be optional and independent of the automation.

#### Scenario: THR-07 Inspect the review
- **WHEN** the developer inspects the draft in tuicr and closes the PR tab
- **THEN** Overview remains available, the review loop continues independently and the developer can reopen the same PR in that session without the launcher submitting a review
