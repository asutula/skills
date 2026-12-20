# Explain tool results without changing worker verdicts

## What the operator sees

A role pane can show successive results like these.

```text
Development server · interrupted (SIGINT)
Command · possible interruption (^C, exit 1)
OpenSpec · command not found
OKF lookup · concept not found
Tests · 2 failed
Tests · passed
```

Use “finished” for a successful command without an explicit test verdict. Keep earlier failures in the history when a retry succeeds. A role stays active until the runner verifies the turn.

## What the events support

The observed Codex failures included commands with exit 1 and a SIGINT termination report, and others with exit 1 and only a trailing `^C`. A check for exit 130 alone would miss both. Prefer structured termination signals, then recognizable process termination reports. For a failed command with only a trailing interrupt marker or conventional exit 130, show uncertainty. A number alone cannot establish intent. Ignore signal names in ordinary output, command arguments and successful test assertions.

In `activity.py`, reuse safe operation categories from the command or tool event. Add specific categories for known development server, project tool and OKF operations. Codex and OpenCode can supply the operation with the result. When providers split calls and results, as Claude Code and Pi do, match their call IDs. Process every relevant block in a message. Keep a bounded map of safe labels per turn in the pane, discard completed entries and clear it on turn changes. For unmatched results use the available category or a generic label.

Only emit fixed phrases, recognized tool names and bounded numeric fields. Use known test summaries for counts. Inspect a bounded portion of provider output privately to recognize common errors. Never copy an arbitrary line, even after stripping terminal escapes. Apply the same policy to the pane and its Rex status. Keep raw events in the existing private turn files. The display has no path to publish comments or change a verdict.

## Where to fix tool discovery

`Workers.start` already forwards PATH to the detached block. `agents.execute` starts the CLI directly with a filtered environment. The logs show missing executables and later commands with PATH adjustments. They do not establish which step lost access.

Compare executable resolution in the runner, detached worker, CLI and nested shell using harmless stand-ins in a disposable worktree. Test a shell that resets PATH. Record only whether each tool resolves at each step. Fix the first demonstrated loss. Preserve the caller’s tool selection and project pins. If the CLI resets PATH internally, provide a scoped way to invoke the runner-resolved tools for that worker, including any needed interpreter. Verify an actual invocation from the reset shell. Passing PATH again to Rex is insufficient evidence.

Keep `shell: "none"`, `login: false`, direct process replacement and Git environment filtering. Avoid hard-coded directories, global shell edits, extra tool grants and automatic installs. Missing optional tools stay optional. Docker or network permission failures remain visible and subject to existing policy.

For projects using OKF, include a short example in shared worker guidance. Search with `scope=project`, then pass the returned `concept_id` unchanged to `okf_show`. Avoid adding a prefix or stripping one that the search actually returned. Respect project instructions and each worker’s available tools.

## Verification boundary

Preserve `rex/worker-exits` and `rex/agent-reviews`. Verify exit receipts, final events, role results, review resolution and hosted checks independently of any pane output. Use synthetic provider events and simulated GitHub responses. Keep private run transcripts out of fixtures.
