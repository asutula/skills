# Project knowledge

Work from the repository root. For missing tools, see [setup](../README.md#start-here).
Use the CLI directly when agent skills are unavailable.

Before substantial work, run `openspec list` to find work to resume.
Before planning or writing, search the project's `knowledge/` by topic
and affected path. Prefer the local `okf` MCP server when connected.
Use `okf_search` with `scope=project` and either `query` (limit 3) or
`for_path`, then `okf_show` with `concept_id`. Leave `bundle` unset.
If unavailable, use the [CLI equivalents](../knowledge/shared/maintain-knowledge.md#find-the-owner).
Use the CLI for attributed writes and run `python3 scripts/check_knowledge.py`
after edits. Check status, sources and review dates. Preserve uncertainty
and never invent approval or verification.

Keep shared files in `knowledge/shared/` starter-owned. Write project
decisions and extensions in other subjects and link them from the bundle index.

Only when the user explicitly requests `okf-consume`, follow the
[project reader](../.agents/skills/okf-consume/SKILL.md) for that question or audit.

[Information ownership](../knowledge/shared/information-ownership.md)
governs ambiguous cases. Express implementation through clear code.
Use `openspec list --specs` and `openspec show <id> --type spec` for
caller promises. Investigate discrepancies before changing a contract.

# Choosing a workflow

Use the project guides for [Explore](../openspec/skills/explore.md),
[Propose](../openspec/skills/propose.md), [Update Change](../openspec/skills/update-change.md)
and [Apply Change](../openspec/skills/apply-change.md). If a skill is unavailable,
follow the corresponding guide with the CLI. Use the table below to choose
the preset even when a personal skill suggests a default.

| Intended outcome | Action |
| --- | --- |
| Think through a question | Explore. Keep discussion read-only unless asked to capture artifacts. Leave Explore before executing tasks. |
| Change a promise to a user or internal caller | `python3 openspec/workflow.py new <name>`. Resolve open product decisions and specify scenarios before implementation. |
| Plan standalone research | `python3 openspec/workflow.py new <name> --preset research` |
| Plan work preserving a contract, including a fix for specified behavior | `python3 openspec/workflow.py new <name> --preset maintenance` |
| Make a trivial edit without changing behavior | Edit and verify directly. |

Use the workflow command to record the starting instructions. Do not use
`--schema` to bypass a preset. For each change, inspect creation instructions
with the chosen `--preset` before creating it.

Keep investigations serving one change in its task list. If maintenance
reveals a new behavioral obligation, pause that part and use the behavioral workflow.

Behavioral changes require a proposal, spec deltas and tasks. Follow the
[task instructions](../openspec/schemas/spec-driven/schema.yaml) to decide
whether a separate design note would help. Read `design.md` if present.

# Start or resume a change

1. Run `python3 openspec/workflow.py check <name>` before resuming or
   editing a change. Stop on failure. Review changed instructions and
   their effect on completed and pending work with the user. Record
   that review with `python3 openspec/workflow.py review <name> --by <reviewer> --note "<impact>"`.
   Never acknowledge changes automatically. Stop on any `lifecycleError`,
   even when the CLI exits successfully.
   Run `openspec status --change <name> --json`. Read existing artifacts.
   For each ready artifact, run `openspec instructions <id> --change <name> --json`.
   Use its template, rules and output path. Recheck status after writing.
2. When ready to execute, run `openspec instructions apply --change <name> --json`.
   Follow lifecycle actions. Keep `tasks.md` as the shared plan. Mark tasks
   complete as verified. Leave blocked tasks open with the blocker and next step.
   When introducing a test suite, [connect it to the shared checks](../knowledge/shared/repository-checks.md#add-application-tests).
3. Review [durable knowledge](../knowledge/shared/maintain-knowledge.md)
   after substantial work. For behavioral changes follow
   [acceptance](../openspec/acceptance.md) before syncing.
4. Route sync and archive requests through
   `openspec instructions archive --change <name> --json` and its checks.
   Stop on failed checks. Sync only as part of `openspec archive <name>`
   for finished work. Never move the change by hand.
   Run `python3 scripts/check.py` on the final tree. Report results, exceptions
   and unresolved work. For a handoff, include the change name.
