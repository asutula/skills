---
name: rex-pr-loop
description: Orchestrate a ready local OpenSpec change in Rex with a Codex coder and two independent Codex reviewers, iterating through GitHub PR comments until human handoff. Use for delegated implementation and review.
---

You are the orchestrator. Run the bundled [runner](scripts/run.py) from the target Git repository root. Resolve the script relative to this skill. Use a trusted local project with Rex, Codex, Git, OpenSpec, Python 3.9+ and authenticated GitHub CLI.

1. Identify the change and preview it with `python3 /path/to/rex-pr-loop/scripts/run.py CHANGE`. Check the selected repository, branch history and plan files. The new branch includes HEAD and the named plan's nonignored edits. Other uncommitted work stays behind. Resolve ambiguous scope with the developer.
2. A live run starts paid workers, pushes a branch, opens a PR and posts agent comments under the active GitHub login. Only run it when authorized for that repository and change. Use `python3 /path/to/rex-pr-loop/scripts/run.py CHANGE --publish`. The default target is origin's default branch on github.com. Use `--base BRANCH` when requested.
3. Keep the runner alive. Report the worktree, Rex session and PR as they appear. Monitor the process. Avoid typing into worker terminals or running a second copy. The default limit is four review rounds, configurable with `--rounds N`.
4. On success, hand back the PR, reviewed commit and both sign-off links. These are agent comments. Leave human review, merge and OpenSpec archive to the developer. Report CI status separately if checked.
5. On interruption, report the last stage and available links. Inspect the printed worktree, saved results and Rex panes before retrying anything. A timed-out worker may still be running. Check GitHub for partial publication. Starting again creates a new branch and may duplicate a PR. Preserve the existing work for manual recovery.
