# Agent skills

## Delegate an OpenSpec change in Rex

Use [rex-pr-loop](skills/rex-pr-loop/SKILL.md) from the target repository.
The current agent coordinates a Codex coder, a spec reviewer and a code
quality reviewer. The runner publishes the coder's PR and their discussion
through your GitHub login. [Two agent sign-offs](knowledge/rex/agent-reviews.md)
on the same commit end the run and leave the PR open for you.

To make the skill available across projects, link the folder into
`~/.agents/skills/` and start a new agent session. Try this prompt.

> Use $rex-pr-loop for add-export. Preview the plan and target first.

Or run the Python script directly from a trusted target checkout. Set
`runner` to the absolute script path in this repository.

```sh
runner=/path/to/skills/rex-pr-loop/scripts/run.py
python3 "$runner" add-export
python3 "$runner" add-export --publish --rounds 4
```

Preview is local. Live runs need Rex, Codex CLI, Git, Python 3.9+, OpenSpec
with a local task list, and GitHub CLI authenticated for a github.com
`origin` with push and PR access. Check the commits on HEAD before publishing.
The new branch starts there and includes local edits under the named change.
Commit any other work the plan depends on first. Use `--base BRANCH` to
override the default target. Each live run opens a new Rex session and
can consume up to three Codex turns per round.

Keep the runner running until it prints the PR, SHA and two comment links.
Each turn uses a fresh context with the prior agent discussion. Other PR
comments and CI are outside the loop. If a worker times out, a revision
changes unexpectedly or the limit is reached, inspect the Rex panes and
`~/.local/state/rex-pr-loop/` before continuing manually. Worktrees and
turn files remain there for inspection. A new invocation starts a new run.

## Start here

Work from the root with Git and Python 3.9+. The preferred setup uses
[mise](https://mise.jdx.dev/getting-started.html).
Review [the shared versions](.mise/conf.d/starter.toml)
and [the app configuration](mise.toml) before trusting them.

```sh
mise trust
mise install
mise exec -- python3 scripts/check.py
```

For the remaining commands, use a shell with the tools on PATH, such as
`mise exec -- bash`. Start agents in the same environment. Run the checks
before the initial commit and keep `.copier-answers.yml` under version control.

Put application tools in `mise.toml`. Copier updates `.mise/conf.d/starter.toml`.
Keep the shared OpenSpec and OKF pins there. If you use `mise lock`, the application
owns both `mise.lock` for root tools and `.mise/mise.lock` for tools in
the shared configuration, along with any files those locks reference.

**Without mise**, put the same versions of OpenSpec and OKF Agent
Memory on PATH and run `python3 scripts/check.py`. Skip OpenSpec and OKF
initialization.

## Work on the application

Run the offline tests with `python3 scripts/check.py --app-only`.

- Read [AGENTS.md](AGENTS.md) and [choose a workflow](.starter/agent-instructions.md#choosing-a-workflow).
- Before importing a report or handoff, [review how to preserve and cite source material](knowledge/shared/maintain-knowledge.md#import-source-material).
- Run `openspec list` to find work and `openspec list --specs` to see published contracts.
- Review [information ownership](knowledge/shared/information-ownership.md),
  [acceptance](openspec/acceptance.md) and [project knowledge](knowledge/index.md).
- If an agent flags a gap in the conventions, [report it to the starter maintainers](knowledge/shared/information-ownership.md#when-no-convention-fits).
- [Connect an agent to OKF](knowledge/shared/maintain-knowledge.md#connect-an-agent-over-mcp)
  or use the CLI. Both Codex and Claude Code have project launchers.
  If a skill is missing, reopen the project or use the linked CLI guides
  in the [shared instructions](.starter/agent-instructions.md#choosing-a-workflow).
  Avoid running `openspec init` or `openspec update` over those files.

Keep project knowledge outside [the shared subject](knowledge/shared/index.md)
and link new subjects from [the bundle index](knowledge/index.md).

## Update the starter

Keep access to the source repository. Start from a clean working tree
on a new branch. You only need [Copier](https://copier.readthedocs.io/)
to create a project or update the starter. To run it on demand with mise
and [uv](https://docs.astral.sh/uv/), replace `VERSION` with the
[starter's Copier pin](https://github.com/asutula/starter/blob/main/mise.toml).

```sh
mise exec copier@VERSION -- copier update --defaults
```

With that version installed directly, run `copier update --defaults`.
Inspect the diff and resolve conflicts before merging. If necessary,
discard the update on the disposable branch and retry from a clean checkout.

Review changes to project-owned defaults manually. Copier preserves existing
copies of these files.

- Extend `AGENTS.md` after the shared reference and keep the preset links
  in `openspec/config.yaml` when adding context, rules or distinct actions.
- Maintain this README, `mise.toml`, `.gitignore`, `.codex/config.toml`,
  `.mcp.json`, `.github/workflows/checks.yml` and `scripts/app-tests.json`.
- Keep your knowledge index and log, project subjects, `openspec/specs/`
  and `openspec/changes/` including evidence and workflow reviews.

Let Copier update the shared tools, `.starter/`, `knowledge/shared/`,
supplied skills, check scripts and OpenSpec workflow files. Review the
release diff before running the new tools.

If the shared pins changed, review them and run `mise lock` if you
maintain a lockfile, then `mise install`. For direct installations,
match the new versions on PATH. Run `python3 scripts/check.py` and
check each active change with
`python3 openspec/workflow.py check <name>`. For changed instructions,
[review their impact](.starter/agent-instructions.md#start-or-resume-a-change)
with the user before recording the review and resuming. Run the checks again.
