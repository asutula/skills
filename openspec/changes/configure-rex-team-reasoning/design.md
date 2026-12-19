# Model and reasoning settings

Keep the explicit `--team PATH` and existing role tables. A developer could request the following team. Model names are examples and depend on account access.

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
reasoning = "high"
```

## Native controls

Use one optional field with native values. A universal scale would lose custom OpenCode variants and imply that effort levels have equal costs across models. Omission means the runner sends no override for that field. Each CLI handles its own defaults, account limits and model compatibility.

| CLI inspected | Request for `reasoning = "high"` | Validation before launch |
| --- | --- | --- |
| Codex 0.177.4 | `-c` followed by `model_reasoning_effort="high"` | Accept a model-specific identifier and encode it as a TOML string. |
| Claude Code 2.1.337 | `--effort high` | Allow `low`, `medium`, `high`, `xhigh`, `max`. |
| Pi 1.10.0 | `--thinking high` | Allow `off`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`. Reject a second selection such as `sonnet:high` combined with `reasoning`. |
| OpenCode 2.5.0 | `--model provider/model#high` | Require a provider and model ID, accept a named variant and reject an existing `#variant` when combining fields. |

These mappings follow the installed CLI help and the Codex app-server schema. OpenCode’s `--thinking` controls display. Leave it untouched. Preserve existing model strings verbatim when `reasoning` is absent. Treat only a recognized final Pi thinking suffix as a conflict so other colons in model IDs remain usable.

## Scope and verification

Validate the TOML once in `agents.team`. Reuse the role selections in preview, `panes.json` and each turn’s `agent.json`. Build the native arguments only in `agents.launch_args`, leaving the saved model and reasoning separate. Keep worker permissions, process exits and result checks as described in `rex/agent-reviews` and `rex/worker-exits`.

Offline preview reports the request. A provider may cap effort or reject the combination. Do not promise the effective level, send a probe to a model, change user configuration or select a fallback. Document the version-sensitive [Codex configuration](https://developers.openai.com/codex/config-reference/) and [Claude effort limits](https://code.claude.com/docs/en/model-config) alongside the examples.
