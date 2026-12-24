"""Publish a single branch and batched, commit-specific GitHub reviews."""

import json
import re
import time

import checks
import plan
import threads
from team import REVIEWERS, note, require, run


def origin():
    url = run("git", "remote", "get-url", "--push", "--all", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", url)
    require(match and run("git", "ls-remote", "--get-url", url) == url,
            "Expected one github.com origin push URL without rewrites")
    return url, match[1]


def api(repo, path="", **payload):
    args = ["gh", "api", "--hostname", "github.com", f"repos/{repo}{path}"]
    if payload:
        return json.loads(run(*args, "--method", "POST", "--input", "-", data=json.dumps(payload)))
    return json.loads(run(*args))


def base_revision(repo, remote, base):
    metadata = api(repo)
    require(metadata["full_name"].lower() == repo.lower() and metadata["permissions"]["push"],
            "Check GitHub repository and push access")
    base = base or metadata["default_branch"]
    run("git", "check-ref-format", "--branch", base)
    ref = f"refs/heads/{base}"
    sha = run("git", "ls-remote", "--exit-code", remote, ref).split()[0]
    run("git", "fetch", "--no-tags", "--no-write-fetch-head", remote, ref)
    run("git", "cat-file", "-e", sha + "^{commit}")
    return base, sha


def verify_tip(state):
    branch = state["team"]["members"]["coder"]["branch"]
    ref = f"refs/heads/{branch}"
    require(run("git", "ls-remote", "--refs", state["remote"], ref) == state["head"] + "\t" + ref,
            "Remote branch moved. Inspect GitHub before continuing")


def verify(state, draft=True, previous=None):
    for attempt in range(5):
        pr = api(state["repo"], state["pull"])
        head, base = pr["head"], pr["base"]
        require(pr["state"] == "open" and pr["draft"] is draft
                and head["repo"]["full_name"].lower() == state["repo"].lower()
                and head["ref"] == state["team"]["members"]["coder"]["branch"]
                and base["ref"] == state["base"] and base["sha"] == state["base_sha"],
                "PR state or branches changed. Inspect the PR before continuing")
        if head["sha"] == state["head"]:
            return
        if head["sha"] != previous or attempt == 4:
            raise ValueError("PR head changed or has not caught up to the push")
        time.sleep(2)


def reply_to(state, item, author, body):
    sent = api(state["repo"], f"{state['pull']}/comments/{item['id']}/replies",
               body=f"**{author} · {state['head'][:10]}**\n\n{body}")
    require(sent["in_reply_to_id"] == item["id"] and sent["node_id"], "Unexpected reply target")
    return sent


def publish(directory, state, result, head):
    repo = state["repo"]
    branch = state["team"]["members"]["coder"]["branch"]
    previous = state["head"]
    if "pull" in state:
        verify(state)
    if head != previous:
        ref = f"refs/heads/{branch}"
        expected = previous + "\t" + ref if "pull" in state else ""
        require(run("git", "ls-remote", "--refs", state["remote"], ref) == expected,
                "Remote branch differs from the expected tip")
        run("git", "push", "--no-follow-tags", "origin", f"{head}:{ref}")
        state["head"] = head
    if "pull" not in state:
        pr = api(repo, "/pulls", title=result["title"], body=result["body"],
                 head=branch, base=state["base"], draft=True)
        state.update(pull=f"/pulls/{pr['number']}", url=pr["html_url"])
        note(directory, state["url"])
    verify(state, previous=previous)
    for item in state["requests"]:
        reply = result["replies"][str(item["id"])]
        sent = reply_to(state, item, "Coder", reply)
        item.update(reply=reply, reply_url=sent["html_url"], reply_node=sent["node_id"])
        note(directory, f"Coder replied   {sent['html_url']}")


def verify_approvals(state):
    require(not state["requests"], "Outstanding reviewer requests")
    threads.verify(state)
    reviews = state["reviews"]
    require(reviews.keys() == REVIEWERS.keys()
            and len({r["id"] for r in reviews.values()}) == len(REVIEWERS),
            f"Distinct approvals required from {', '.join(REVIEWERS)}")
    for role, receipt in reviews.items():
        plan.check_evidence(state, role, receipt)
        saved = api(state["repo"], f"{state['pull']}/reviews/{receipt['id']}")
        require(saved["commit_id"] == state["head"] and saved["state"] == "COMMENTED"
                and saved["html_url"] == receipt["link"]
                and saved["body"].replace("\r\n", "\n") == receipt["body"].replace("\r\n", "\n"),
                f"{role} approval changed on GitHub")


def finding_body(finding):
    if "basis" in finding:
        label = {"violation": "Documented violation", "defect": "Engineering defect"}
        return f"**{label[finding['basis']]}** · {finding['body']}"
    return finding["body"]


def review(directory, state, results, pending):
    repo, pull, head = state["repo"], state["pull"], state["head"]
    requests, approvals = [], {}
    for role in REVIEWERS:
        verify(state)
        result = results[role]
        verdict = result["verdict"]
        label = "Approved" if verdict == "approve" else "Changes requested"
        body = f"**{role.title()} agent · {label} · {head}**\n\n{result['body']}"
        for item in state["requests"]:
            if item["role"] != role:
                continue
            key = str(item["id"])
            decision = result["threads"][key]
            reason = finding_body(decision)
            if decision["action"] == "resolve":
                threads.resolve(directory, state, item, pending[key])
                body += f"\n\nResolved [thread {key}]({item['url']}) · {reason}"
            else:
                sent = reply_to(state, item, f"{role.title()} agent", reason)
                requests.append(dict(item, followup=reason, followup_url=sent["html_url"],
                                     followup_node=sent["node_id"]))
                note(directory, f"{role} kept open   {sent['html_url']}")
        if result.get("threads"):
            verify(state)
        comments = [dict(path=c["path"], side=c["side"], line=c["line"],
                         body=f"**{role.title()} agent · {i}**\n\n{finding_body(c)}")
                    for i, c in enumerate(result["comments"], 1)]
        # The agent team shares the author's login. Record each verdict in a submitted review.
        receipt = api(repo, pull + "/reviews", commit_id=head, body=body,
                      event="COMMENT", comments=comments)
        path = f"{pull}/reviews/{receipt['id']}"
        require(receipt["commit_id"] == head and receipt["state"] == "COMMENTED",
                f"Unconfirmed {role} review")
        note(directory, f"{role}   {label}   {receipt['html_url']}")
        if verdict == "approve":
            approvals[role] = dict(id=receipt["id"], body=body, link=receipt["html_url"])
            if "task_evidence" in result:
                approvals[role]["task_evidence"] = result["task_evidence"]
        elif comments:
            posted = api(repo, path + "/comments?per_page=100")
            require(len(posted) == len(comments), f"Inspect missing inline comments for {role}")
            # The list endpoint may only return diff positions. Recover our exact anchors
            # by matching the numbered bodies, independent of GitHub's response order.
            by_body = {c["body"].replace("\r\n", "\n"): c for c in comments}
            for c in posted:
                original = by_body.pop(c["body"].replace("\r\n", "\n"), None)
                require(original and original["path"] == c["path"] and not c.get("in_reply_to_id"),
                        "Unexpected inline comment. Inspect the posted review")
                require(c["node_id"] and type(c["id"]) is int, "Missing GitHub comment identity")
                requests.append(dict(original, role=role, id=c["id"], node=c["node_id"], url=c["html_url"]))
    verify(state)
    state["requests"] = requests
    state["reviews"] = approvals


def ready(directory, state):
    require(not state["requests"], "Outstanding reviewer requests")
    threads.verify(state)
    report = state["checks"]
    require(report["head"] == state["head"] and not report["pending"] and not report["failed"],
            "Current PR checks have not cleared")
    run("gh", "pr", "ready", state["url"], "--repo", "github.com/" + state["repo"])
    verify(state, draft=False)
    verify_tip(state)
    verify_approvals(state)
    state["checks"] = checks.confirm(state)
    state.update(stage="ready", approvals={role: r["link"] for role, r in state["reviews"].items()})
    note(directory, f"Ready for human review   {state['head'][:10]}   {state['url']}")
