# repository-verification Specification

## Purpose

Give skills contributors and agents independent results for shared repository checks and the offline skills suite, locally and in CI.

## Requirements

### Requirement: Run shared and skills checks independently
Contributors SHALL be able to run `python3 .starter/check.py` for shared verification and `python3 -m unittest discover -s tests -v` for all offline skills tests from the repository root. Neither command SHALL require the retired runner or application registry. Project instructions SHALL require both on the final tree after archive.

#### Scenario: VER-01 Verify a clean checkout
- **WHEN** a contributor follows the documented setup and runs each command separately
- **THEN** the shared command checks instructions, links, OpenSpec and knowledge without running the skills tests, and test discovery runs the full offline suite without the shared runner

#### Scenario: VER-02 Distinguish failures
- **WHEN** an isolated test assertion fails on an otherwise valid tree, or a shared contract check fails with passing skills tests
- **THEN** the affected command exits unsuccessfully and the other result remains independently observable

#### Scenario: VER-03 Verify the final archive
- **WHEN** an agent verifies the tree after an OpenSpec archive and any spec sync
- **THEN** the project instructions call for both commands on that tree and require reporting any failure even if both passed before archive

### Requirement: Report separate CI results
CI SHALL provide one Starter-managed `Verify contracts and knowledge` job and a distinct project-owned `Skills tests` job. Each SHALL run its corresponding local check independently and expose its own result for the revision.

#### Scenario: VER-04 Cover review and integration events
- **WHEN** a pull request including a draft, a push to main, a merge group or a manual dispatch triggers the corresponding workflows
- **THEN** both jobs are available for that event, each once per workflow trigger, with no duplicate shared job

#### Scenario: VER-05 Preserve skills coverage on branch pushes
- **WHEN** a contributor pushes a feature branch
- **THEN** the push triggers the full skills suite while the managed push trigger remains limited to main

#### Scenario: VER-06 Expose a failing suite
- **WHEN** a skills assertion fails in CI while shared verification succeeds on the same revision
- **THEN** the skills job fails visibly and the shared job independently reports success
