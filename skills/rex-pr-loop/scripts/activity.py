"""Reduce untrusted JSON events to small, printable activity labels."""

import re
from pathlib import PurePath


def filename(path):
    # Never interpolate arbitrary commands, arguments, URLs or assistant text.
    if not isinstance(path, str):
        return ""
    name = PurePath(path).name
    if re.fullmatch(r"[A-Za-z0-9_.+-]{1,60}", name) and not name.startswith("."):
        return " " + name
    return ""


def shell(command):
    if not isinstance(command, str):
        return "Running command"
    for pattern, label in (
        (r"(?<![\w.-])\.starter/check\.py(?=$|[\s'\";&|])", "Checking contracts and knowledge"),
        (r"\b(pytest|unittest|vitest|jest|test|xcodebuild)\b", "Running tests"),
        (r"\bopenspec\s+validate\b|openspec/acceptance\.py", "Validating OpenSpec"),
        (r"\bopenspec\b", "Inspecting plan"),
        (r"\bgit\s+(diff|show)\b", "Inspecting changes"),
        (r"\bgit\s+(status|log|rev-parse)\b", "Checking Git revision"),
        (r"\b(rg|grep|find)\s", "Searching files"),
        (r"\b(cat|head|tail|sed|less)\s", "Reading files"),
    ):
        if re.search(pattern, command):
            return label
    return "Running command"


def tool(name, args):
    name = str(name).lower()
    args = args if isinstance(args, dict) else {}
    path = filename(args.get("file_path") or args.get("filePath") or args.get("path"))
    if name in ("shell", "bash", "command_execution", "powershell"):
        return shell(args.get("command"))
    if name == "read":
        return "Reading" + (path or " file")
    if name in ("edit", "write", "apply_patch", "multiedit"):
        return "Editing" + (path or " files")
    if name in ("grep", "glob", "ls", "find"):
        return "Searching files"
    if name in ("websearch", "webfetch", "web_search"):
        return "Searching web"
    if name in ("todowrite", "todo_list"):
        return "Updating plan"
    if name == "structuredoutput":
        return "Submitting response"
    if name == "mcp_tool_call" or name.startswith("mcp__"):
        return "Calling MCP tool"
    return "Using tool"


def codex(event):
    item = event.get("item") or {}
    name = item.get("type")
    if event["type"] == "turn.started":
        return "Working"
    if name == "reasoning":
        return "Thinking" if event["type"] == "item.started" else "Working"
    if name == "agent_message":
        return "Response received" if event["type"] == "item.completed" else "Writing response"
    if name == "file_change":
        paths = item.get("changes") or [{}]
        suffix = filename(paths[0].get("path")) if len(paths) == 1 else ""
        return ("Updated" if event["type"] == "item.completed" else "Editing") + (suffix or " files")
    if (name in ("command_execution", "mcp_tool_call", "web_search", "todo_list")
            and event["type"] in ("item.started", "item.completed")):
        label = tool(name, item)
        if event["type"] == "item.completed":
            if item.get("status") == "failed" or item.get("exit_code") not in (None, 0):
                return "Tool failed"
            return label + " · finished"
        return label


def claude(event):
    kind = event["type"]
    if kind == "stream_event":
        data = event["event"]
        if data["type"] == "content_block_start":
            block = data["content_block"]
            if block["type"] == "tool_use":
                return tool(block["name"], block.get("input"))
            return {"thinking": "Thinking", "text": "Writing response"}.get(block["type"])
        if data["type"] == "message_start":
            return "Working"
    if kind in ("assistant", "user"):
        for block in event["message"]["content"]:
            if block.get("type") == "tool_use":
                return tool(block["name"], block.get("input"))
            if block.get("type") == "tool_result":
                return "Tool failed" if block.get("is_error") else "Tool finished"
    if kind == "system":
        if event.get("status") == "compacting":
            return "Compacting context"
        return {"api_retry": "Retrying request", "permission_denied": "Permission denied",
                "init": "Starting"}.get(event.get("subtype"))


def opencode(event):
    kind = event["type"]
    if kind == "tool_use":
        part = event["part"]
        state = part["state"]
        if state.get("status") == "error":
            return "Tool failed"
        label = tool(part["tool"], state.get("input"))
        return label + " · finished" if state.get("status") == "completed" else label
    return {"step_start": "Working", "text": "Response received",
            "reasoning": "Reasoning reported", "retry": "Retrying request"}.get(kind)


def pi(event):
    kind = event["type"]
    if kind == "message_update":
        block = event["assistantMessageEvent"]
        return {"thinking_start": "Thinking", "thinking_end": "Working",
                "text_start": "Writing response", "toolcall_start": "Preparing tool"}.get(block["type"])
    if kind == "tool_execution_start":
        return tool(event["toolName"], event["args"])
    if kind == "tool_execution_end":
        return "Tool failed" if event.get("isError") else "Tool finished"
    return {"agent_start": "Starting", "turn_start": "Working", "compaction_start": "Compacting context",
            "compaction_end": "Working", "auto_retry_start": "Retrying request",
            "auto_retry_end": "Working"}.get(kind)


def activity(agent, event):
    """Ignore unknown or malformed observations. Never turn them into verdicts."""
    try:
        kind = event["type"]
        if kind in ("turn.failed", "error"):
            return "Agent reported an error"
        if kind in ("turn.completed", "result", "agent_settled"):
            return "Awaiting verification"
        return {"codex": codex, "claude": claude, "opencode": opencode, "pi": pi}[agent](event)
    except (TypeError, AttributeError, IndexError, KeyError):
        return None
