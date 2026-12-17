# Observe a Rex PR run from one tab

## Why

Developers following a long PR review need to see what is happening without sifting through a new terminal transcript for every turn.

## What Changes

- Add `rex-run-overview` with a single Overview tab, detached role turns, on-demand logs and explicit worker completion checks.

## Impact

This changes the live Rex layout for the skill in `rex/agent-reviews`. Preview, role responsibilities, PR discussion and sign-off requirements stay intact. Existing sessions remain as they are.
