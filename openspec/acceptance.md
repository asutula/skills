# Behavioral acceptance

Use this procedure for a local `spec-driven` change with Python 3 and OpenSpec
(tested with 2.4.1). Run it while the current specs still describe the previous
behavior. Sync as part of archive so the comparison remains available.

## Before implementation

[Reconcile requirements](../.starter/agent-instructions.md#reconcile-behavioral-requirements)
with published specs and related active work. Repeat on resume and after
integration. Once deltas exist, use `python3 openspec/check_contracts.py`
to spot shared targets in this checkout.

Give each scenario a permanent ID in the heading, for example
`#### Scenario: EXP-01 Retry after a lost response`. Use the ID in the test
name, test metadata or manual verification task. A scenario's observable
outcome defines success.

```sh
python3 openspec/acceptance.py scope add-export
```

For each new capability, include a `## Purpose` of at least 50 characters
in its delta. Scope previews new specs in a temporary project and runs
strict validation before implementation. Fix errors in the named delta
and rerun scope. Existing capabilities keep their published purpose.

Plan checks for every scenario in the affected requirements. A `retire` entry
uses the previous scenario's ID. Verify the withdrawal or replacement promised
by the change. Review unexpected retirements before proceeding.

## Record an observation

Run the planned check. Substitute the actual change, IDs and evidence in
these examples. Group IDs only when the same observation covers all of them.

```sh
python3 openspec/acceptance.py record add-export passed EXP-01 \
  --revision build-481 --environment staging --by alex --method manual \
  --evidence "After a lost response, retry returned job 17 and only one job was listed."
```

Use `failed` or `inconclusive` for unsuccessful checks. For external results,
supply a durable run or report reference and the observation time with
`--at 2026-12-01T14:00:00Z`. The default time is now. Keep secrets and
personal data out of records.

An exception requires explicit approval for the named scenarios and revision.
Identify the approver and cite the authorization. Never infer approval from
missing evidence or a failed check.

```sh
python3 openspec/acceptance.py record add-export exception EXP-02 \
  --revision build-481 --environment staging --by release-owner \
  --reason "Provider sandbox unavailable until Friday" --evidence "Release decision RD-42"
```

## Decide whether to archive

Recheck the baseline and concurrent work before publication. Resolve conflicts
and confirm any prerequisites have landed. A passing evidence check covers
only the contract it evaluated. Review related obligations even when the
checker reports no overlap.

```sh
python3 openspec/acceptance.py check add-export --revision build-481
# After reconciliation and completion of the task list
python3 openspec/acceptance.py check add-export --revision build-481 --archive
```

The latest observation by time governs each ID. Only a pass or an authorized
exception permits acceptance. Changing the proposed contract or an affected
baseline requirement makes the change's evidence stale. Reverify before
recording fresh evidence. Use `--revision` for a single build. For evidence
spanning multiple builds, omit the flag and review each reported revision
against the implementation being accepted.

Confirm the evidence and approval references, run the affected regression
checks, and reconcile any durable decisions or operational changes with OKF.
Stop on discrepancies. Report exceptions separately from passes.

OpenSpec delivers the pre-archive check as an agent instruction. Direct CLI
archive can bypass it. The change's `acceptance.jsonl` travels into the archive,
where [repository checks](../knowledge/shared/repository-checks.md)
verify coverage independently against the archived contract.
Keep subsequent regression runs in their execution systems, keyed by scenario ID.
