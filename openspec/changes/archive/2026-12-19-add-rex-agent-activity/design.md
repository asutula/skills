# Role panes and worker processes

Keep the single Rex window. Split the initial Overview into two columns and split each column below. Each role has a long-lived display and a new detached process per turn. A display tails local events, prints only allowlisted summaries, and reports status via OSC 7501. It can be closed without losing an exit receipt. Keep a running clock on one terminal line so normal scrollback contains meaningful transitions.

Use an explicit team file with a per-role agent and optional model. Continue using Codex when omitted. Keep provider flags and final-event parsing outside the review loop. Read-only tools may lack shell access, so supply non-Codex reviewers the git diff. Agent CLIs vary in local tool permissions and require trusted configuration. Avoid blanket approval. Treat raw worker logs as sensitive.

Keep the native exit behavior recorded in `rex/worker-exits`. Redirect the worker's event stream to a private file before replacing the launcher with the CLI. Read the final result separately after the Rex exit. Preserve the orchestrator's checks in `rex/agent-reviews` and `rex/review-threads`. Pinning the display to a role does not imply reusing a model session.
