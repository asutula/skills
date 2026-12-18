"""Explicit Rex destinations shared by the PR runner and offline demo."""

import argparse
import json
import re

from workspace import command


def session_id(value):
    if not re.fullmatch(r"session:[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", value):
        raise argparse.ArgumentTypeError("Use the full Rex session ID from rex ls --json")
    return value


def session_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--session", type=session_id, metavar="SESSION_ID",
                       help="open background tabs in this existing Rex session")
    group.add_argument("--new-session", action="store_true",
                       help="create a dedicated Rex session (default without a target)")


def check_session(root, session):
    """Reject stale targets before worktree creation or publication."""
    if session is None:
        return
    snapshot = json.loads(command(root, "rex", "window", "ls", "-s", session, "--json"))
    if not isinstance(snapshot, dict) or snapshot.get("session_id") != session:
        raise ValueError(f"Rex did not confirm the requested session {session}")


def tab_suffix(directory):
    """Preserve the unique run ending when shortening a long change name."""
    name = directory.name
    if len(name) > 32:
        name = name[:22] + "…" + name[-9:]
    return " · " + name
