# Separate observation from worker completion

A dedicated Rex session has one visible monitor. The orchestrator records concise progress locally and the monitor displays it with Rex program status (OSC 7501). A worker can emit terminal sequences or arbitrary text, so worker output stays in its own block. Rex capture remains available after exit. This trades retained blocks for diagnostic history in a bounded run.

Use the server's detached block API and explicit session and block IDs. Run the child directly with login disabled. On the local Mac, the API default used a login process that returned zero for failed children. Keep each worker as one process with one final message. Validate the exit payload and consult the block's recorded exit if a wait response is lost. Never infer a decision from an event notification alone.

Only the existing PR verification path may produce a successful handoff. A missing observation never triggers a repeat of a publication operation. Existing runs retain their original layout.
