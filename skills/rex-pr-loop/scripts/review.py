"""Publish one PR and coordinate verified review rounds."""

import json
import re

from workers import REVIEWERS, Workers
from workspace import check_plan, command, commit, git


def origin(root):
    remote = git(root, "remote", "get-url", "--push", "--all", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
    if not match:
        raise ValueError("Expected one github.com HTTPS or SSH push URL for origin")
    return remote, match[1]


class GitHub:
    def __init__(self, root, base):
        self.root = root
        self.remote, self.repo = origin(root)
        metadata = self.api("")
        if metadata["full_name"].lower() != self.repo.lower() or not metadata["permissions"]["push"]:
            raise ValueError(f"Check repository name and push permission for {self.repo}")
        self.base = base or metadata["default_branch"]
        git(root, "check-ref-format", "--branch", self.base)
        git(root, "fetch", "--no-tags", self.remote, "refs/heads/" + self.base)
        self.base_sha = git(root, "rev-parse", "FETCH_HEAD")
        git(root, "merge-base", self.base_sha, "HEAD")
        print(f"Publishing to {self.repo} against {self.base} ({self.base_sha})", flush=True)

    def api(self, path, **payload):
        args = ["gh", "api", "--hostname", "github.com", f"repos/{self.repo}{path}"]
        data = None
        if payload:
            args.extend(["--method", "POST", "--input", "-"])
            data = json.dumps(payload).encode()
        return json.loads(command(self.root, *args, data=data))

    def push(self, branch, head):
        git(self.root, "push", "--no-follow-tags", self.remote, f"{head}:refs/heads/{branch}")

    def open(self, branch, message):
        pr = self.api("/pulls", head=branch, base=self.base,
                      title=message["title"], body=message["body"])
        self.number = int(pr["number"])
        self.url = pr["html_url"]
        print(f"PR {self.url}", flush=True)

    def verify(self, branch, head):
        pr = self.api(f"/pulls/{self.number}")
        if (pr["state"] != "open" or pr["head"]["sha"] != head or pr["head"]["ref"] != branch
                or pr["head"]["repo"]["full_name"].lower() != self.repo.lower()
                or pr["base"]["ref"] != self.base or pr["base"]["sha"] != self.base_sha):
            raise RuntimeError(f"PR state, head or base changed. Inspect {self.url}")

    def post(self, role, number, head, message):
        decision = {"approve": "APPROVE", "request_changes": "REQUEST CHANGES",
                    "ready": "REPLY"}[message["decision"]]
        body = f"**{role} agent · {decision} · round {number}**\n\nCommit `{head}`\n\n{message['body']}"
        posted = self.api(f"/issues/{self.number}/comments", body=body)
        print(f"{role} {decision} {posted['html_url']}", flush=True)
        return {"id": int(posted["id"]), "link": posted["html_url"], "body": body}

    def confirm(self, posted):
        comment = self.api(f"/issues/comments/{posted['id']}")
        if (comment["body"].replace("\r\n", "\n").strip() != posted["body"].replace("\r\n", "\n").strip()
                or not comment["issue_url"].endswith(f"/issues/{self.number}")
                or comment["html_url"] != posted["link"]):
            raise RuntimeError(f"Could not confirm comment at {posted['link']}")
        return {"link": comment["html_url"], "body": comment["body"]}


def run_loop(root, change, branch, head, github, rounds):
    workers = Workers(root, change)
    discussion = []

    def code(number, previous):
        job = workers.start("Coder", number, previous, github.base_sha, discussion)
        message = workers.finish(job)
        check_plan(root, change, expected="all_done")
        new = commit(root, branch, previous, message["files"], message["title"])
        if number:
            github.verify(branch, previous)
        if new != previous:
            github.push(branch, new)
        elif not number:
            raise ValueError("Coder provided no changes")
        return new, message

    head, initial = code(0, head)
    github.open(branch, initial)
    for number in range(1, rounds + 1):
        github.verify(branch, head)
        jobs = [workers.start(role, number, head, github.base_sha, discussion)
                for role in REVIEWERS]
        reviews = {job[0]: workers.finish(job) for job in jobs}
        github.verify(branch, head)
        posted = [github.post(role, number, head, reviews[role]) for role in REVIEWERS]
        discussion.extend(github.confirm(comment) for comment in posted)
        github.verify(branch, head)
        if all(reviews[role]["decision"] == "approve" for role in REVIEWERS):
            links = [comment["link"] for comment in posted]
            if len(set(links)) != len(REVIEWERS):
                raise ValueError("Expected two distinct sign-offs")
            print(json.dumps(dict(ready_for_human_review=github.url, commit=head,
                                  sign_offs=links), indent=2), flush=True)
            return
        if number == rounds:
            raise RuntimeError(f"Review limit reached on {github.url}")
        head, reply = code(number, head)
        github.verify(branch, head)
        discussion.append(github.confirm(github.post("Coder", number, head, reply)))
