"""Publish one PR and coordinate verified review rounds."""

import json
import re
import time
from uuid import uuid4

from workers import REVIEWERS, Workers
from workspace import check_plan, command, commit, git


def origin(root):
    remote = git(root, "remote", "get-url", "--push", "--all", "origin")
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", remote)
    if not match:
        raise ValueError("Expected one github.com HTTPS or SSH push URL for origin")
    # The base fetch uses the push URL, which can differ from origin's fetch URL.
    if git(root, "ls-remote", "--get-url", remote) != remote:
        raise ValueError("Git would rewrite the validated origin URL during fetch")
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
        ref = f"refs/rex-pr-loop/{uuid4().hex}"
        git(root, "fetch", "--no-tags", "--no-write-fetch-head", self.remote,
            f"refs/heads/{self.base}:{ref}")
        try:
            self.base_sha = git(root, "rev-parse", ref)
            git(root, "merge-base", self.base_sha, "HEAD")
        finally:
            git(root, "update-ref", "-d", ref)
        print(f"Publishing to {self.repo} against {self.base} ({self.base_sha})", flush=True)

    def api(self, path, *, timeout=120, **payload):
        args = ["gh", "api", "--hostname", "github.com", f"repos/{self.repo}{path}"]
        data = None
        if payload:
            args.extend(["--method", "POST", "--input", "-"])
            data = json.dumps(payload).encode()
        return json.loads(command(self.root, *args, data=data, timeout=timeout))

    def check_origin(self):
        if origin(self.root) != (self.remote, self.repo):
            raise ValueError("Origin changed during publication")

    def push(self, branch, head, expected):
        self.check_origin()
        ref = f"refs/heads/{branch}"
        result = git(self.root, "push", "--porcelain", "--no-follow-tags",
                     f"--force-with-lease={ref}:{expected}", "origin", f"{head}:{ref}")
        # Git reports an up-to-date ref as success even if the lease did not match.
        if any(line.startswith("=\t") for line in result.splitlines()):
            raise RuntimeError(f"Remote {branch} was already at {head}. Inspect before retrying.")

    def verify_remote_head(self, branch, head):
        # The PR can still show the reviewed commit after the branch has moved.
        self.check_origin()
        ref = f"refs/heads/{branch}"
        observed = git(self.root, "ls-remote", "--refs", self.remote, ref)
        if observed != f"{head}\t{ref}":
            raise RuntimeError(f"Remote head mismatch at {self.url}. Expected {ref} at {head}. "
                               f"Observed {observed or 'missing branch'}.")

    def open(self, branch, message):
        pr = self.api("/pulls", head=branch, base=self.base,
                      title=message["title"], body=message["body"])
        self.number = int(pr["number"])
        self.url = pr["html_url"]
        print(f"PR {self.url}", flush=True)

    def verify(self, branch, head, *, previous=None):
        path = f"/pulls/{self.number}"
        pr = self.api(path)
        reads = 1
        while True:
            source, base = pr["head"], pr["base"]
            repo = (source["repo"] or {}).get("full_name", "")
            if (pr["state"] != "open" or repo.lower() != self.repo.lower()
                    or source["ref"] != branch or base["ref"] != self.base
                    or base["sha"] != self.base_sha):
                break
            if source["sha"] == head:
                return
            # Only the first verification after a revision push may see the old head.
            if previous is None or source["sha"] != previous or reads >= 4:
                break
            print(f"{self.url} still reports {previous}, waiting for {head}", flush=True)
            time.sleep(1)
            pr = self.api(path, timeout=3)
            reads += 1

        raise RuntimeError(
            f"PR state, head or base mismatch at {self.url} on read {reads}. "
            f"Expected open {self.repo}:{branch}@{head} into {self.base}@{self.base_sha}. "
            f"Observed {pr['state']} {repo}:{source['ref']}@{source['sha']} "
            f"into {base['ref']}@{base['sha']}.")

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
            github.push(branch, new, previous if number else "")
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
            github.verify_remote_head(branch, head)
            print(json.dumps(dict(ready_for_human_review=github.url, commit=head,
                                  sign_offs=links), indent=2), flush=True)
            return
        if number == rounds:
            raise RuntimeError(f"Review limit reached on {github.url}")
        previous = head
        head, reply = code(number, previous)
        github.verify(branch, head, previous=previous if head != previous else None)
        discussion.append(github.confirm(github.post("Coder", number, head, reply)))
