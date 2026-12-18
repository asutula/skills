# Keep review decisions independent of the viewer

The runner owns publication under the shared identity described by `rex/agent-reviews`.
Workers return structured findings and replies. The runner assigns IDs and
checks ownership and completeness before acting. One open finding needs one
coder reply and an explicit answer from its reviewer on the next pass.
An outdated diff, a disappearing draft and an empty list in tuicr prove nothing.

Use GitHub review comments for code and issue comments linked to the original
for PR-wide feedback. Record the latter's state locally because GitHub has no
PR-wide review thread. Verify remote IDs, exact comment bodies, resolution and
revision before handoff. Preserve discussion locally for manual recovery on
ambiguous writes. Never resolve a human thread or retry a publication blindly.

Rex can open the PR in a floating layer using the run's session and window IDs.
Keep the optional viewer outside the runner's wait and approval paths.
