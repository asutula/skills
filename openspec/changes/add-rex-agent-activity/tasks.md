# Follow agent activity in Rex

See [design](design.md) for the split between observation and control.

## 1. Stream and verify worker turns

- [x] 1.1 Support role selection and the four headless adapters. Check ACT-01 and ACT-05 with configuration, launch, permission and failure fixtures.
- [x] 1.2 Translate events into safe role activity and render live elapsed time and native status. Test ACT-03 with all four formats, quiet intervals and hostile input.

## 2. Follow the whole loop

- [x] 2.1 Create the persistent layout and a local demonstration. Check ACT-02 and ACT-04 with simulated events in isolated Rex.
- [x] 2.2 Verify ACT-06 through a mixed simulated review, regression test exits and handoff, and document use and limitations.
- [x] 2.3 Review code, contracts, knowledge and evidence, record acceptance for ACT-01 through ACT-06 and run the repository checks.
