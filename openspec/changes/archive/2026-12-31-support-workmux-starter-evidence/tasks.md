# Support Starter evidence in the workmux PR loop

## 1. Preserve reviewed workflow history

- [x] 1.1 Update `skills/workmux-pr-loop/SKILL.md`, worker prompts and README. For WMX-35 and WMX-36, exercise the pause, developer review, attributed impact note, validation and same-run resume in a disposable Starter checkout. Verify a worker cannot acknowledge drift on the developer's behalf.
- [x] 1.2 In `skills/workmux-pr-loop/scripts/plan.py`, verify the selected log against its proposal and last published history before publication and archive. Check raw Git bytes and regular file modes, validate every appended record and require the target's workflow check. Test all presets with Starter's actual review and check commands in `tests/test_workmux.py` (WMX-35 through WMX-38).
- [x] 1.3 Simulate subsequent revisions and archive reversal. Confirm a second reviewed append succeeds, while tampering with either earlier entry, appending malformed records, changing another log or leaving stale inputs blocks progress before the next push (WMX-36 through WMX-38).

## 2. Carry supporting findings through review

- [x] 2.1 Allow the selected Starter change's regular `findings.md` alongside existing evidence. Update worker guidance and the WMX-34 tests. Use local Git and OpenSpec to verify both research outcomes, protected checklist text and independent review ownership (WMX-32 through WMX-34).
- [x] 2.2 Exercise a behavioral change with an agreed `AGENTS.md` edit, reviewed append, findings and acceptance evidence. Simulate all three reviews and CI on both revisions and compare archived evidence with the reviewed files. Test a maintenance findings revision without workflow drift (WMX-39, WMX-40).
- [x] 2.3 Test unsafe paths, file modes, missing acceptance, plan edits, other changes and non-Starter runs. Confirm a findings file alone grants no other permission and ordinary prompts still work without OpenSpec (WMX-41, WMX-42).

## 3. Verify the contract

- [x] 3.1 Record observations for WMX-32 through WMX-42. Run `python3 .starter/check.py` and `python3 -m unittest discover -s tests -v` from the root. Keep skills tests in `.github/workflows/checks.yml`.
- [x] 3.2 Review code, contracts, acceptance evidence and durable knowledge. Reconcile active changes and check acceptance before archive.
