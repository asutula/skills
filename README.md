# Agent skills

## Take a prompt through PR review with workmux

[workmux-pr-loop](skills/workmux-pr-loop/SKILL.md) lets your current agent
coordinate four persistent Codex conversations. Link it from this checkout
and start a new agent session in the target GitHub repository.

```sh
mkdir -p ~/.agents/skills
ln -s "$PWD/skills/workmux-pr-loop" ~/.agents/skills/
```

> Use $workmux-pr-loop to fix empty CSV exports. Include a header row
> when no records match and add a regression test.

Use a local Rex server, [workmux with Codex hooks](https://workmux.dev/guide/status-tracking/),
Git, Python 3.9+ and authenticated Codex and GitHub CLIs. The coder starts at
the remote base tip. Open the new Rex session's **Team** tab to watch the
workmux dashboard and PR activity, or jump into a role's tab.

The caller opens a draft and sends inline requests and failing GitHub checks
back to the coder together. Three reviewers check every revision. **Behavior**
checks the requested outcomes. **Failure** looks for defects and regressions.
**Engineering** checks code quality and correctness against the project's
architecture, tooling, documented decisions and existing patterns. It reports
the sources it checked to the orchestrator. Only documented violations or
demonstrable engineering problems can block its approval.

Verdicts appear under your GitHub account as labeled reviews. Each reviewer
decides which of their own findings to resolve. The caller closes those threads on
GitHub and posts any follow-ups in the original discussions. Handoff requires
all three reviewers to approve the same commit, all agent threads to be resolved
and no pending or failing checks. Skipped and neutral checks allow handoff,
as does a repository with no reported checks. The PR stays open for you.

### Start with an OpenSpec proposal

Propose and refine the change on your current branch. Leave the plan
uncommitted. Once you agree on the scope, ask your agent to run the loop.

> Use $workmux-pr-loop to apply, verify and archive the OpenSpec change
> `add-csv-export`. Bring the PR back to me for review.

The agent runs `start --change add-csv-export`. Workmux creates the branch
and worktree. The first commit contains the pending files from that change
directory. Once verified, the runner cleans up those edits in your checkout,
leaving other changes and ignored files alone. A file with different staged
and unstaged edits needs reconciliation before transfer.

The coder applies the plan. If a task calls for an independent review, the
orchestrator assigns that part to an existing reviewer. The coder still
verifies the rest of the task before the draft opens. The orchestrator checks
the review evidence. Once all three reviewers approve and checks clear, the
runner completes the assigned checkboxes, archives the change and syncs the
specs in a separate commit on the same PR. All three reviewers and CI check
the final revision before handoff.

If an agreed edit such as an `AGENTS.md` update changes Starter instructions,
the coder pauses. Review the impact on completed and pending tasks with
the orchestrator. It records your review and impact note with
[`review-workflow`](skills/workmux-pr-loop/SKILL.md#openspec-mode) in the
same run. Publication and archive require the confirmed append, intact
history and a passing Starter workflow check.

All three Starter presets allow optional supporting evidence in a regular,
non-executable `findings.md` beside `tasks.md`. Behavioral changes still
require acceptance evidence. Only research can update the final `## Outcome`
of `tasks.md` with OKF references or a reason for retaining nothing. The
runner still checks the original question, stopping criterion and task
definitions before publication.

Plain prompt runs work without OpenSpec.

### Verify an archive and refresh installed skills

At each `archive-N`, the orchestrator selects the local checks required by
the reviewed project. Starter v3 projects always run `python3 .starter/check.py`
after sync and before the selected commands. That check covers contracts
and knowledge only. A missing runner blocks the archive. Starter v2 is
unsupported. Plain OpenSpec projects need no Starter installation.

For example, a Python project can require the following command in its
project instructions. Supply the arguments at archive time.

```sh
python3 "$loop" advance "$run" "$stage" \
  --project-check '["python3","-m","unittest","discover","-s","tests","-v"]'
```

Repeat the option for each required command in order. Use
`--no-project-checks` only when none apply. Starter projects require an
explicit choice. A check failure stops before the archive commit and push.
Inspect the uncommitted archive and staged work before
[recovering the run](skills/workmux-pr-loop/SKILL.md#recover).

For symlinked skills, update the source checkout and start a new agent
session. For copied skills, compare local edits to both `workmux-pr-loop`
and `rex-pr-loop` before refreshing their full directories in each install
location, including `.agents/skills` and `.claude/skills` where applicable.
Keep local test requirements in the target project's instructions. For
example, retain `pnpm check` there and pass `--project-check '["pnpm","check"]'`
on archive. Verify the sequence in a disposable checkout before retiring
any local patches.

## Delegate an OpenSpec change in Rex

Use [rex-pr-loop](skills/rex-pr-loop/SKILL.md) from the target repository.
The current agent coordinates a coder, a spec reviewer and a code
quality reviewer. The runner publishes a draft PR and agent discussions
through your GitHub login. After required CI passes, all findings are resolved and
[both agents sign off](knowledge/rex/agent-reviews.md) on the same commit,
it marks the PR ready for your review and leaves it open.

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

Preview is local. Live runs need Rex, the selected agent CLIs, Git, Python 3.9+, OpenSpec
with a local task list, and GitHub CLI authenticated for a github.com
`origin` with push, draft PR, checks, commit status and review thread access. Check the commits on HEAD before publishing.
The new branch starts there and includes local edits under the named change.
Commit any other work the plan depends on first. Use `--base BRANCH` to
override the default target. Each live run can consume up to three agent turns per round.

### Verify hosted CI

For a plan that requires hosted CI, separate the local work from the
verification that needs a PR. In the change's `tasks.md`, write for example

```markdown
- [ ] 3.1 Run the local test suite.
- [ ] 3.2 [hosted-ci] Verify that the PR checks pass.
```

Check the preview's `hosted_ci` list. The marker belongs at the start of the
task after any task number. Only those predeclared boxes can stay open for
the draft. The coder returns `awaiting_ci` and the runner watches GitHub
while the two reviewers work. A blocked worker still stops the run.

| Plan | Checks needed on each revision |
| --- | --- |
| Any plan with required GitHub status checks | All required checks must succeed. |
| Marked plan without required checks | At least one check must report. All reported checks must succeed. |
| Unmarked plan without required checks | Optional checks do not gate handoff. |

The marker covers this policy as a whole. Make any specific mandatory job
required in GitHub. The runner sends failed checks to the coder with review
feedback, including short excerpts of failed Actions logs when available.
Review the selected provider's access to these logs before publishing.
Missing checks and pending checks have a 30-minute wait per round by default.
Use `--ci-timeout SECONDS` to adjust it. Skipped checks do not count as success.
Make sure checks run on draft PRs and checklist-only commits.

Once review and CI pass, the runner checks off the deferred tasks and records
the tested commit and checks link in one commit. Allow at least two rounds
with `--rounds` (default four). Both reviewers and CI check the new commit.
The final result links to the last revision's checks, avoiding another push.

### Choose where the tabs open

The skill keeps **Overview** and **PR #N** in the orchestrator's Rex session
when its ID is known. Both open in the background and carry the same run
suffix. You can also name the session in your prompt. If the origin is
unknown, the skill uses a dedicated session. Each run gets its own worktree.

For direct CLI use, find the full session ID with `rex ls --json` and pass
`--session SESSION_ID` to both preview and publication. Preview reports
the requested destination offline. A live run checks the ID before creating
the worktree. Use `--new-session` or omit both options for a dedicated session.

### Choose a team

All three roles default to Codex. With Python 3.11+, pass the same TOML file
to preview and publication to override individual roles. The
[example team](skills/rex-pr-loop/team.example.toml) uses an OpenCode coder,
a Codex spec reviewer and a Claude Code quality reviewer. Each declared role
needs an `agent`. The runner sends overrides only for fields you set.
For example, two roles can use the same model at different reasoning levels.

```toml
[coder]
agent = "codex"
model = "gpt-5.4"
reasoning = "high"

[reviewers.spec]
agent = "codex"
model = "gpt-5.4"
reasoning = "medium"

[reviewers.quality]
agent = "claude"
model = "sonnet"
```

| Agent | What to put in `reasoning` |
| --- | --- |
| `codex` | A model-supported [reasoning effort](https://developers.openai.com/codex/config-reference/), such as `high`. |
| `claude` | `low`, `medium`, `high`, `xhigh` or `max`, subject to [model and account limits](https://code.claude.com/docs/en/model-config). |
| `pi` | `off`, `minimal`, `low`, `medium`, `high`, `xhigh` or `max`. Omit the field when using an inline level such as `sonnet:high`. |
| `opencode` | A variant name for an explicit `model = "provider/model"`. For an inline `provider/model#variant`, omit `reasoning`. |

The offline preview shows the requested settings. Each CLI resolves omitted
fields and may limit effort or reject an unsupported combination. The runner
keeps the same choices across review rounds and stops on a reported failure.

```sh
team=/path/to/skills/rex-pr-loop/team.example.toml
python3 "$runner" add-export --team "$team"
python3 "$runner" add-export --team "$team" --publish
```

Choose trusted CLIs and projects. Code, plans and discussion may go to
each selected model provider. Codex uses its own workspace sandbox.
Other coders can run commands with your account's access, subject to
the CLI's permissions. Claude Code may need preconfigured permissions
for tests. Other reviewers get the diff and file search and reading tools
without shell access. OpenCode uses its 2.x permission format. Pi and
OpenCode return JSON by instruction. Invalid results stop the run.

### Follow a run

Try the layout with `python3 skills/rex-pr-loop/scripts/demo.py --session SESSION_ID`
or substitute `--new-session`. The demo replays a simulated review without starting
agents or contacting GitHub. With tuicr installed, the second tab shows
a local **Sample diff**. The panes stay open for inspection.

Keep the runner alive and watch **Overview**.
The top left pane shows the current round, commit, CI progress, finding counts and PR links.
The other three panes follow Coder, Spec and Quality across rounds.
They show reported activity, elapsed time and time since the last event
after ten quiet seconds. Activity detail varies by CLI. Silence alone tells
you nothing about completion. Each turn gets a detached Rex block and a
fresh context with the prior agent discussion. Unrelated human discussions
stay outside the loop.

Each finding gets an ID such as `Quality-1-2` (the second quality finding
in round 1). Single lines, ranges and files have GitHub review threads.
PR-wide findings use top-level comments with replies linked to the original.
The runner tracks those resolutions in `discussion.json` beside the worktree.
The coder answers each open finding. Only its reviewer can request closure
after checking the fix or explanation. Outdated threads still need a verdict.
Unexpected edits, resolutions or outside replies in a managed thread stop the run.

With [tuicr](https://github.com/agavra/tuicr) installed, the runner opens the
draft in a second tab named **PR #N** without moving focus. The same tab stays
open across rounds. Use `:reload` when you want the latest revision or comments,
`:comments all` to include outdated and resolved threads, and `:q` to exit.
Follow the Overview links for PR-wide exchanges.

Closing the viewer leaves the review loop running. Use the **Reopen review**
command printed in Overview to restore a closed tab. If tuicr fails at startup
and Rex keeps the error tab, close that tab before retrying. The launcher
never sends keystrokes or submits a review. The PR link works without tuicr.

Use full IDs for diagnostics because several runs can share labels. Get
the role pane ID from `panes.json` and the worker ID from the turn's
`block.json` in the run directory, for example `Spec-1/block.json`.
`Coder-0` implements the plan. `Spec-1` and `Quality-1` review it.
`Coder-1` responds if needed, then the next review is round 2.

```sh
rex block ls -s SESSION_ID
rex capture -s SESSION_ID -b PANE_ID --trim --unwrap
rex block call -s SESSION_ID -b PANE_ID program_status
rex capture -s SESSION_ID -b WORKER_ID --trim --unwrap
rex block call -s SESSION_ID -b WORKER_ID process
```

The runner checks each worker's exit and structured result, then verifies
the run's findings, both sign-off comments and the PR and remote commit before reporting
**Ready**. If it stops, inspect the last milestone, GitHub and the run
directory under `~/.local/state/rex-pr-loop/`. It contains `overview.jsonl`,
`panes.json`, the worktree and each turn's `block.json`, raw `events.jsonl`
and available results. Keep these files private. They can contain code,
prompts and sensitive tool output. A timed-out
worker can still be running. A new invocation starts a new run.

## Start here

Work from the root with Git and Python 3.9+. The preferred setup uses
[mise](https://mise.jdx.dev/getting-started.html).
Review [the shared versions](.mise/conf.d/starter.toml)
and [the app configuration](mise.toml) before trusting them.

```sh
mise trust
mise install
mise exec -- python3 .starter/check.py
mise exec -- python3 -m unittest discover -s tests -v
```

For the remaining commands, use a shell with the tools on PATH, such as
`mise exec -- bash`. Start agents in the same environment. Run the checks
before the initial commit and keep `.copier-answers.yml` under version control.

Put application tools in `mise.toml`. Copier updates `.mise/conf.d/starter.toml`.
Keep the shared OpenSpec and OKF pins there. If you use `mise lock`, the application
owns both `mise.lock` for root tools and `.mise/mise.lock` for tools in
the shared configuration, along with any files those locks reference.
Starter CI uses the shared lock when present. Keep Linux x64 resolutions
current in that lock. Without it the job installs the shared pins directly.

**Without mise**, put the same versions of OpenSpec and OKF Agent
Memory on PATH and run both commands below. Skip OpenSpec and OKF initialization.

## Work on the application

Run both checks before completing a change and again after archiving it.
Report each result, including any failures on the final tree.

| Command | GitHub job | Coverage |
| --- | --- | --- |
| `python3 .starter/check.py` | [Verify contracts and knowledge](.github/workflows/starter.yml) | Shared instructions, links, OpenSpec history and acceptance, and OKF |
| `python3 -m unittest discover -s tests -v` | [Skills tests](.github/workflows/checks.yml) | Offline tests with local Git and OpenSpec, simulated workers and GitHub responses |

Both workflows run on pull requests including drafts, merge groups, manual
dispatch and pushes to `main`. Skills tests also run on feature branch
pushes. Check both results on the PR. Add new skills tests under `tests/`
and keep any required setup in the project workflow.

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
  `.mcp.json` and the project-owned `.github/workflows/checks.yml`.
- Keep your knowledge index and log, project subjects, `openspec/specs/`
  and `openspec/changes/` including evidence and workflow reviews.

Let Copier update `.github/workflows/starter.yml`, the shared tools,
`.starter/`, `knowledge/shared/`,
supplied skills, check scripts and OpenSpec workflow files. Review the
release diff before running the new tools.

If the shared pins changed, review them and run `mise lock` if you
maintain a lockfile, then `mise install`. For direct installations,
match the new versions on PATH. Check each active change with
`python3 openspec/workflow.py check <name>`. For changed instructions,
[review their impact](.starter/agent-instructions.md#start-or-resume-a-change)
with the user before recording the review and resuming. Run both checks
above and confirm that both jobs still report on the update PR.
