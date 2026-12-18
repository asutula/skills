# Open the pull request in a second Rex tab

## Why

Developers want to switch between the live PR and the role histories without obscuring Overview or launching the viewer manually.

## What Changes

- Add `rex-pr-tab` to open tuicr in a second background tab when a run creates its draft. Keep the PR open across rounds and show a sample diff in the offline demo.

## Impact

This supersedes the single-tab and floating-view behavior in the pending `rex-run-overview` and `rex-review-threads` plans. Retain the four role and overview panes, the manual viewer command and independent GitHub verification in `rex/review-threads`. Missing tuicr must leave the review loop usable.
