---
name: rex-pr-loop
description: Orchestrate a ready local OpenSpec change in Rex with a Codex coder and two independent Codex reviewers, iterating through GitHub PR comments until human handoff. Use for delegated implementation and review.
---

You are the orchestrator. Run the bundled [runner](scripts/run.py) from the target Git repository root. Resolve the script relative to this skill. Use a trusted local project with Rex, Codex, Git, OpenSpec, Python 3.9+ and authenticated GitHub CLI.

1. Identify the change and preview it with `python3 /path/to/rex-pr-loop/scripts/run.py CHANGE`. Check the selected repository, branch history and plan files. The new branch includes HEAD and the named plan's nonignored edits. Other uncommitted work stays behind. Resolve ambiguous scope with the developer.
2. A live run starts paid workers, pushes a branch, opens a draft PR, posts agent feedback, resolves review threads and marks the PR ready under the active GitHub login. Only run it when authorized for that repository and change. Use `python3 /path/to/rex-pr-loop/scripts/run.py CHANGE --publish`. The default target is origin's default branch on github.com. Use `--base BRANCH` when requested.
3. Keep the runner alive. Share the worktree, Rex session and PR as they appear. Follow the single **Overview** tab or `overview.jsonl` beside the worktree. Relay review decisions, revision changes and blockers. The default limit is four review rounds, configurable with `--rounds N`.
4. Wait for the runner's successful exit and `ready_for_human_review` result. Rex program status is for progress only. The runner checks worker exits, structured results, comments and the PR and remote revisions. Hand back the PR, reviewed commit and both sign-off links. These are agent comments. Leave human review, merge and OpenSpec archive to the developer. Report CI status separately if checked.
5. On interruption, report the last stage and available links. Inspect the worktree, saved results, detached workers and GitHub for partial publication. Starting again creates a new branch and may duplicate a PR. Preserve the existing work for manual recovery.

Track findings in `discussion.json` beside the worktree. Line, range and file findings use native GitHub threads. PR-wide findings use linked top-level comments with runner-tracked status. The coder replies to every open finding. Each reviewer verifies and closes only their own findings. Treat outdated threads as open until resolution is confirmed. Leave unrelated human threads alone.

On request, run the printed **Review in Rex** command (`python3 /path/to/rex-pr-loop/scripts/view.py RUN_DIRECTORY`) to open tuicr over Overview. Use `:reload` after revisions and `:comments all` for outdated or resolved threads. Leave the developer's local drafts and submission controls untouched. Follow PR-wide links in Overview. The viewer is optional.

For diagnostics use the printed session and turn label, such as `Coder-0` for implementation, `Spec-1` or `Quality-1` for the first reviews, and `Coder-1` for the response. Each turn's `block.json` beside the worktree records the full IDs. A timed-out worker can still be running. Avoid sending input or starting a second copy.

```sh
rex block ls -s SESSION_ID
rex block call -s SESSION_ID -b Quality-1 process
rex capture -s SESSION_ID -b Quality-1 --trim --unwrap
```
