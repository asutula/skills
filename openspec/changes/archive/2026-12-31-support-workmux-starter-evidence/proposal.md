# Let workmux carry Starter workflow reviews and findings

## Why

A planned edit to `AGENTS.md` changes Starter's workflow inputs. Even after the developer reviews the impact, workmux rejects the resulting `workflow.jsonl` entry. It also rejects supporting findings for behavioral and maintenance work.

## What Changes

- Let `workmux-pr-loop` accept append-only reviews for the selected Starter change after explicit review with the developer and successful Starter validation.
- Allow an optional `findings.md` beside `tasks.md` for all three Starter presets. Keep `## Outcome` edits specific to research and preserve behavioral acceptance checks.

## Impact

In `workmux-pr-loop`, this extends `Delegate an agreed OpenSpec plan` (WMX-10) and supersedes only the cross-schema findings restriction in `Research evidence` (WMX-34). `Independent OpenSpec review tasks`, `PR checks as coder feedback` and `Archive in the reviewed PR` retain their gates. Plain prompts, non-Starter projects and Starter itself require no changes.

The active `improve-rex-worker-diagnostics` proposal and deltas cover a separate skill and can land independently. No known work shares these requirements. Verification follows `shared/repository-checks` and the offline approach in `rex/workmux-targets`.
