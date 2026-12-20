# Plan a change

Use this workflow to plan. Stop at the requested planning boundary.
If explicitly asked to execute as well, finish the plan first, then switch
to Apply. An invitation to explore alone authorizes no writes.

<!-- upstream: clarify -->
1. **Understand the request and clarify material ambiguity**

   If no clear input is provided, ask the user (open-ended, no preset options):
   > "What change do you want to work on? Describe what you want to build or fix."

   From their description, derive a kebab-case name (e.g., "add user authentication" → `add-user-auth`).

   **IMPORTANT**: Do NOT proceed without understanding what the user wants to build.

   If the request contains ambiguity that would materially affect scope, externally observable behavior, compatibility, or acceptance criteria, ask the user before creating the change. For minor details, make a reasonable assumption and record it in the planning artifacts.
<!-- end -->

2. **Read project instructions**

   Run `openspec instructions create --json` in the project. Check the
   selected root and read its context. Stop on an error or missing root.

3. **Select the schema**

   Use [Choosing a workflow](../../.starter/agent-instructions.md#choosing-a-workflow) for the
   intended outcome. Resolve any mismatch between the requested schema
   and the outcome. Preserve the preset of an existing change.
   For new work, refresh step 2 with `--preset <name>` for that choice.
   For behavioral work, [reconcile requirements](../../.starter/agent-instructions.md#reconcile-behavioral-requirements)
   before writing the proposal. Record relevant overlap in **Impact**.

4. **Start or resume**

   For new work, stop on `lifecycleError`. Handle any `lifecycle.before`
   actions once according to `lifecycle.handling`. Run the creation command
   in the workflow table and handle `lifecycle.completed` only on success.
   For existing work, read the current artifacts first. Use
   [Update Change](update-change.md) to revise completed artifacts.

<!-- upstream: order -->
5. **Get the artifact build order**
   ```bash
   openspec status --change "<name>" --json
   ```
   Parse the JSON to get:
   - `applyRequires`: array of artifact IDs needed before implementation (e.g., `["tasks"]`)
   - `artifacts`: list of all artifacts, each with its `status` and its `requires` edges (the artifact IDs it directly depends on)
   - `planningHome`, `changeRoot`, `artifactPaths`, and `actionContext`: path and scope context. Use these instead of assuming repo-local paths.
<!-- end -->

6. **Prepare the required artifacts**

   Follow `applyRequires` and its dependencies. Keep the shared plan
   in `tasks.md`. Follow the task instructions for optional design notes.

<!-- upstream: artifacts -->
   Loop through artifacts in dependency order (artifacts with no pending dependencies first):

   a. **For each artifact that is `ready` (dependencies satisfied)**:
      - Get instructions:
        ```bash
        openspec instructions <artifact-id> --change "<name>" --json
        ```
      - The instructions JSON includes:
        - `context`: Project background (constraints for you - do NOT include in output)
        - `rules`: Artifact-specific rules (constraints for you - do NOT include in output)
        - `template`: The structure to use for your output file
        - `instruction`: Schema-specific guidance for this artifact type
        - `skipped`/`warning`: present when the change declares skip_specs and this artifact must NOT be created - stop and pick another artifact
        - `resolvedOutputPath`: Resolved path or pattern to write the artifact
        - `dependencies`: Completed artifacts to read for context
      - Read any completed dependency files for context - always re-read them from disk, even if you saw them earlier in the conversation (the user may have edited them)
      - **Inspect the relevant project before drafting**: Read `context` and `rules` first, then inspect relevant implementation, nearby tests, configuration, and documentation outside `openspec/`. Keep inspection read-only and proportional to the change; reuse findings for later artifacts and inspect more only as needed.
        - Identify the target project from the request and project context; the planning home may be separate from the code. If the target is unclear, ask. For greenfield or non-code changes, inspect the available structure and relevant documents. If source is unavailable, state the limitation and ask when it materially affects the plan.
        - Ground scope, approach, and tasks in what you find. Distinguish observed behavior from assumptions and proposed additions; surface conflicts with existing specs instead of silently deciding which is correct.
        - Do this discovery now, rather than leaving generic "explore the codebase" or "make a plan" tasks for implementation. Keep any necessary follow-up investigation specific to an unresolved question.
      - Choose the output path before creating anything. If `resolvedOutputPath` is a glob, follow `instruction` to choose a concrete path inside `changeRoot` that matches the glob, and verify it remains inside `changeRoot` after resolving symlinks, both in its parent directories and in the file itself if it already exists; if it does not, stop and tell the user. Otherwise the output path is `resolvedOutputPath`
      - If the `instruction` field delegates creation to a specific skill or command, invoke it only if it can write the artifact to that output path; otherwise stop and tell the user. Then verify the artifact file exists at that output path
      - Otherwise create the artifact file using `template` as the structure and write it to that output path
      - Apply `context` and `rules` as constraints - but do NOT copy them into the file
      - Show brief progress: "Created <artifact-id>"
<!-- end -->

   b. Recheck status after each write and check coverage of every affected
      capability. Leave skipped artifacts alone and stop on unresolved
      dependencies.

<!-- upstream: status -->
7. **Show final status**
   ```bash
   openspec status --change "<name>"
   ```
<!-- end -->

Summarize the plan and unresolved choices. Leave execution to the
[apply workflow](apply-change.md) when the user authorizes it.
