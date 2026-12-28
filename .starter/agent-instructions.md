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

In change artifacts, [cite stable references](../knowledge/shared/repository-checks.md#keep-change-references-stable)
using OKF IDs, capability paths and requirement headings, scenario IDs,
change names or plain repository paths in backticks. Keep relative Markdown
links within the same change. Never use them in spec deltas, which also
move into published specs. External URLs are fine.

# Reconcile behavioral requirements

Compare caller promises when proposing or revising behavior, before starting
or resuming implementation, after a merge or rebase and again before archive.

1. Read the relevant published specs and scenarios. Run `openspec list` and
   inspect related active proposals and deltas, including plans without
   deltas yet. Consider known work on other branches. Compare behavior even
   across different headings or capabilities. Published specs remain the
   baseline until archive.
2. In the proposal's **Impact**, identify affected requirements by capability
   and heading. Explain what changes or is superseded. For overlapping or
   dependent changes, name them and resolve scope and publication order.
   Independent changes can proceed in parallel.
3. Preserve unaffected obligations. Explicitly modify, remove or rename
   superseded requirements in the selected change's deltas. If the baseline
   or assumptions shifted, reconcile the proposal, deltas, tasks and planned
   checks. Reverify affected behavior and refresh stale evidence.
4. Stop affected work and hold archive for unresolved contradictions or
   unmet dependencies. Ask the user to resolve conflicting product intent.
   Never edit another change without authorization. A
   [shared target warning](../knowledge/shared/repository-checks.md#reconcile-overlapping-changes)
   prompts review even when the plans are compatible.

# Start or resume a change

1. Run `python3 openspec/workflow.py check <name>` before resuming or
   editing a change. Stop on failure. For unsafe links, fix the reported
   references and rerun the check. For workflow drift, review changed instructions and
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
   Follow project-specific verification instructions. Run relevant tests
   and builds, verify application behavior and [integrate new suites into
   project CI](../knowledge/shared/repository-checks.md#add-application-tests).
   Record behavioral acceptance evidence. A passing starter check alone
   says nothing about application behavior.
3. Review [durable knowledge](../knowledge/shared/maintain-knowledge.md)
   after substantial work. For behavioral changes follow
   [acceptance](../openspec/acceptance.md) before syncing.
4. After verifying the last task or resuming an `all_done` change,
   [finish the selected change](#finish-a-change). Use the same procedure
   for explicit sync or archive requests.

# Finish a change

During execution, continue through archive without asking for separate
permission. Apply this only to the selected change. A read-only request,
planning session or warning about another change does not authorize archive.

1. Confirm the checklist is complete and the results still apply. For
   behavioral work, [reconcile requirements](#reconcile-behavioral-requirements)
   and verify the acceptance evidence. For maintenance,
   verify the preserved contract and regression results. For research,
   check the recorded outcome and its OKF references or the reason nothing
   was retained. Reconcile durable knowledge for every preset.
2. Keep the change active if verification or acceptance is outstanding,
   a check fails, a review or required approval is pending, or the user
   asks to wait. Report the change name, blocker and next step. Never
   infer approval from completed tasks.
3. Run `openspec instructions archive --change <name> --json` and follow
   all applicable lifecycle actions in order. Stop on errors or a hold.
   Once eligible, run `openspec archive <name> --yes`. Sync behavioral
   specs only through archive. Never move a change by hand.
4. Confirm the archive and any published spec changes. Run
   `python3 .starter/check.py` and applicable project checks on the final
   tree. Report the change name, archive location, results, authorized
   exceptions and unresolved work.
   Report any failure after archive explicitly.
