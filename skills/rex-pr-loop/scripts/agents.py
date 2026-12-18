"""Headless agent commands and provider-specific final results."""

import json
import os
from pathlib import Path

from workspace import worktree_env


ROLES = ("Coder", "Spec", "Quality")
AGENTS = ("codex", "claude", "opencode", "pi")


def team(path=None):
    data = {}
    if path:
        try:
            import tomllib
        except ImportError:
            raise ValueError("--team needs Python 3.11+ for TOML support") from None
        with Path(path).open("rb") as stream:
            data = tomllib.load(stream)
    reviewers = data.pop("reviewers", {})
    if (data.keys() - {"coder"} or not isinstance(reviewers, dict)
            or reviewers.keys() - {"spec", "quality"}):
        raise ValueError("Use [coder], [reviewers.spec] and [reviewers.quality]")
    choices = {}
    for role in ROLES:
        entry = (data if role == "Coder" else reviewers).get(role.lower(), {"agent": "codex"})
        if (not isinstance(entry, dict) or entry.keys() - {"agent", "model"}
                or entry.get("agent") not in AGENTS):
            raise ValueError(f"Invalid {role} configuration. Choose an agent from {AGENTS}")
        model = entry.get("model")
        if model is not None and (not isinstance(model, str) or not model or model.startswith("-")
                                  or not model.isprintable() or any(c.isspace() for c in model)):
            raise ValueError(f"Invalid {role} model")
        choices[role] = entry
    return choices


def launch_args(folder, binary, mode, choice, env):
    """Build argv directly. The prompt goes through stdin, never shell interpolation."""
    agent = choice["agent"]
    model = ["--model", choice["model"]] if "model" in choice else []
    review = mode == "read-only"
    if agent == "codex":
        return [binary, "exec", "--ephemeral", "--json", "--sandbox", mode, *model,
                "--output-schema", str(folder / "schema.json"),
                "--output-last-message", str(folder / "result.json"), "-"]
    if agent == "claude":
        tools = "Read,Glob,Grep" if review else "Read,Glob,Grep,Edit,Write,Bash"
        # The coder can request shell commands under the operator's existing rules.
        allowed = "Read,Glob,Grep" if review else "Read,Glob,Grep,Edit,Write"
        return [binary, "-p", "--output-format", "stream-json", "--verbose",
                "--include-partial-messages", "--no-session-persistence", "--strict-mcp-config",
                "--permission-mode", "dontAsk", "--tools", tools, "--allowedTools", allowed,
                "--json-schema", (folder / "schema.json").read_text(), *model]
    if agent == "pi":
        tools = "read,grep,find,ls" if review else "read,grep,find,ls,bash,edit,write"
        return [binary, "--mode", "json", "--no-session", "--no-extensions", "--no-mcp",
                "--tools", tools, *model]
    if agent == "opencode":
        args = [binary, "run", "--standalone", "--format", "json", "--archived", *model]
        if review:
            # OpenCode 2.x. A named primary agent avoids inheriting build's tool grants.
            rules = [dict(action="*", resource="*", effect="deny")]
            rules.extend(dict(action=tool, resource="*", effect="allow")
                         for tool in ("read", "glob", "grep"))
            config = {"agents": {"rex-review": {"mode": "primary", "permissions": rules}}}
            env["OPENCODE_CONFIG_CONTENT"] = json.dumps(config)
            args.extend(["--agent", "rex-review"])
        return args
    raise ValueError(f"Unknown agent {agent}")


def execute(folder, binary, mode):
    if Path.cwd() != folder.parent / "worktree":
        raise ValueError("Rex started in the wrong directory")
    choice = json.loads((folder / "agent.json").read_text())
    env = worktree_env()
    argv = launch_args(folder, binary, mode, choice, env)
    # No pipe or shell between Rex and the worker. Keep stderr in the detached terminal.
    with (folder / "prompt").open("rb") as prompt, (folder / "events.jsonl").open("xb") as events:
        os.dup2(prompt.fileno(), 0)
        os.dup2(events.fileno(), 1)
    os.execve(binary, argv, env)


def final_result(folder, agent):
    """After Rex confirms exit, accept only the provider's terminal response."""
    final = folder / "result.json"
    last = {}
    answer = None
    with (folder / "events.jsonl").open("rb") as stream:
        for line in stream:
            if not line.strip():
                continue
            event = json.loads(line)
            if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                raise ValueError("Malformed worker event")
            kind = event["type"]
            if kind in ("turn.failed", "error"):
                raise ValueError(f"{agent} reported {kind}")
            if agent == "opencode":
                if kind == "step_start":
                    answer = None
                elif kind == "text":
                    answer = event["part"]["text"]
            elif agent == "pi":
                if kind in ("agent_start", "turn_start", "message_start"):
                    answer = None
                if kind == "message_end":
                    msg = event["message"]
                    if msg["role"] == "assistant" and msg.get("stopReason") == "stop":
                        answer = "".join(p["text"] for p in msg["content"] if p["type"] == "text")
            last = event

    kind = last.get("type")
    if agent == "codex" and kind == "turn.completed":
        return final
    if (agent == "claude" and kind == "result" and last.get("subtype") == "success"
            and last.get("is_error") is False):
        message = last.get("structured_output")
    elif (agent == "opencode" and kind == "step_finish" and isinstance(last.get("part"), dict)
          and last["part"].get("reason") == "stop"):
        message = json.loads(answer) if answer else None
    elif agent == "pi" and kind == "agent_settled" and last.get("aborted") is False:
        message = json.loads(answer) if answer else None
    else:
        raise ValueError(f"Missing or unsuccessful {agent} final event in {folder.name}")
    if not isinstance(message, dict):
        raise ValueError(f"Missing {agent} response")
    with final.open("x") as stream:
        json.dump(message, stream)
    return final
