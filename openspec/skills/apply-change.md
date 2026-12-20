# Execute a change

After selecting the change, run `python3 openspec/workflow.py check <name>`
before editing. Stop on failure and follow the project review procedure.

Use the existing schema and the pending tasks to determine what work belongs
here. Read any design note alongside the context files. Follow project
acceptance and knowledge requirements even when the CLI calls them advisory.
For behavioral work, [reconcile requirements](../../.starter/agent-instructions.md#reconcile-behavioral-requirements)
on start or resume, after integration and before archive, including on
`all_done`. Hold publication for unresolved conflicts or dependencies.

<!-- upstream: apply -->
1. **Select the change**

   If a name is provided, use it. Otherwise:
   - Infer from conversation context if the user mentioned a change
   - Auto-select if only one active change exists
   - If ambiguous, run `openspec list --json` to get available changes and ask the user to select one

   Always announce: "Using change: <name>" and how to override (e.g., `openspec-apply-change <other>`).

2. **Check status to understand the schema**
   ```bash
   openspec status --change "<name>" --json
   ```
   Parse the JSON to understand:
   - `schemaName`: The workflow being used (e.g., "spec-driven")
   - `planningHome`, `changeRoot`, and `actionContext`: planning scope and edit constraints
   - Which artifact contains the tasks (typically "tasks" for spec-driven, check status for others)

3. **Get apply instructions**

   ```bash
   openspec instructions apply --change "<name>" --json
   ```

   This returns:
   - `contextFiles`: artifact ID -> array of concrete file paths (varies by schema - could be proposal/specs/design/tasks or spec/tests/implementation/docs)
   - Progress (total, complete, remaining)
   - Task list with status, source path, and source line
   - Dynamic instruction based on current state
   - Optional `context`: current required project instruction input from the selected root
   - Optional `operationGuidance`: current advisory guidance for apply
   - `missingArtifacts` (when present): required artifact ids with no output
   - Optional `lifecycle` (`before`, `completed`, `handling`) or `lifecycleError`: project lifecycle actions for this run. Older CLIs omit both. When both are absent, skip every lifecycle step below.

   **Handle states:**
   - If `state: "blocked"`: show the message and pause implementation. Skip lifecycle actions.
     - If `missingArtifacts` is non-empty: show the missing artifacts and the recovery step from the CLI’s `instruction` field. Keep the selected store on any follow-up command.
     - Otherwise, follow the CLI instruction to create or repair the schema-configured tracking file from existing planning artifacts. Do not assume another artifact is ready or start implementation while blocked.
<!-- end -->

   - Stop on any `lifecycleError`. For `state: "all_done"`, read the context
     and all context files below, skip apply's `lifecycle.before` and go
     directly to step 7. The CLI's review reminder still applies.
   - For `ready`, continue with implementation.

<!-- upstream: context -->
   Treat `context` as a required prompt-level input. Read and consider it, and
   apply relevant project facts, conventions, and constraints while implementing.
   Treat `operationGuidance` as optional additive advice. Read and consider every
   entry, and follow entries that are applicable and compatible with the built-in
   workflow.

   Keep both fields separate from CLI-returned state, missing artifacts, tasks,
   progress, `contextFiles`, and the built-in `instruction`. They are not
   evidence of task completion, do not replace the built-in instruction, and do
   not permit bypassing a blocked state. If context conflicts with the built-in
   instruction, an explicit user choice, or a CLI-controlled value, report the
   conflict and preserve the controlling value. If guidance is inapplicable or
   conflicts with those controlling inputs, do not follow it and explain why.
   These are prompt-level behavior contracts, not enforceable checks.

4. **Read context files**

   Read every file path listed under `contextFiles` from the apply instructions output.
<!-- end -->

<!-- upstream: lifecycle -->
   Do not copy `context` or `operationGuidance` verbatim into implementation
   files or planning artifacts unless the user separately asks for that content.

   When ready to implement, once per start or resume and before any edits:
   - If `lifecycleError` is present: report its `issues` and `fix`, and stop before editing anything.
   - If `lifecycle.before` is present: handle it following `lifecycle.handling`.

5. **Show current progress**

   Display:
   - Schema being used
   - Progress: "N/M tasks complete"
   - Remaining tasks overview
   - Dynamic instruction from CLI
<!-- end -->

6. **Work through pending tasks**

   Follow the schema instruction for the current task. In research, gather
   evidence and reconcile the outcome with OKF. In maintenance, compare
   against the existing contract. For behavioral work, follow
   [acceptance](../acceptance.md). Leave blocked tasks open with a reason
   and next step. Verify the result before changing a checkbox.

<!-- upstream: progress -->
   - Before editing, confirm the checkbox at the returned `sourcePath` and `line` still matches the task description; if it does not, rerun the apply instructions and use the refreshed location
   - Mark the task complete at its returned `sourcePath` and `line`: `- [ ]` → `- [x]`
   - Rerun the apply instructions and confirm that task is now done and progress changed
   - Continue to next task

   Ignore `lifecycle` and `lifecycleError` on these reruns. Lifecycle actions come only from the Step 3 read.

   **Pause if:**
   - Task is unclear → ask for clarification
   - Implementation reveals a design issue → suggest updating artifacts
   - A task needs work beyond what the spec and tasks describe, or you are tempted to drop, narrow, defer, or accept exceptions to specified behavior to make it fit → surface the added scope and ask; do not absorb it silently
   - Error or blocker encountered → report and wait for guidance
   - User interrupts
<!-- end -->

7. **Finish the selected change or report a hold**

   Report tasks completed this session and overall progress. If paused,
   explain the blocker and next step. Leave the change active and skip
   `lifecycle.completed`.

   When the latest state is `all_done`, including on resume, handle
   `lifecycle.completed` from step 3 once according to `lifecycle.handling`.
   Stop on any error. Continue through [Finish a change](../../.starter/agent-instructions.md#finish-a-change)
   without requesting separate archive approval. Respect pending checks,
   reviews, required approvals and instructions to wait.
