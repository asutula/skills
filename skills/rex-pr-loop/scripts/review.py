"""Publish one PR and coordinate verified review rounds."""

import json
import re
import time
from uuid import uuid4

from discussion import Discussion, confirm
from findings import check_answers
from hosted_ci import HostedCI
from overview import Overview
from view import offer
from workers import REVIEWERS, Workers
from workspace import Checklist, command, commit, git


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

    def api(self, path, /, *, timeout=120, **payload):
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
        pr = self.api("/pulls", head=branch, base=self.base, draft=True,
                      title=message["title"], body=message["body"])
        self.number = int(pr["number"])
        self.node = pr["node_id"]
        self.draft = True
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
            if pr.get("draft") is not self.draft:
                raise RuntimeError(f"Unexpected PR draft status at {self.url}")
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

    def graphql(self, query, **variables):
        data = json.dumps(dict(query=query, variables=variables)).encode()
        result = json.loads(command(self.root, "gh", "api", "--hostname", "github.com",
                                    "graphql", "--input", "-", data=data))
        if result.get("errors") or not result.get("data"):
            raise RuntimeError(f"GitHub GraphQL failed: {result.get('errors')}")
        return result["data"]

    def ready(self):
        data = self.graphql("""
          mutation($id: ID!) {
            markPullRequestReadyForReview(input: {pullRequestId: $id}) {
              pullRequest { id isDraft }
            }
          }
        """, id=self.node)
        pr = data["markPullRequestReadyForReview"]["pullRequest"]
        if pr["id"] != self.node or pr["isDraft"] is not False:
            raise RuntimeError(f"Could not mark {self.url} ready")
        self.draft = False


def run_loop(root, change, branch, head, github, rounds, choices=None, session=None, ci_timeout=1800):
    plan = Checklist(root, change)
    with Overview(root.parent) as overview:
        workers = Workers(root, change, overview, choices, session)
        coordinate(workers, branch, head, github, rounds, plan, ci_timeout)


def coordinate(workers, branch, head, github, rounds, plan, ci_timeout=1800):
    report = workers.overview.report
    discussion = Discussion(github, workers.root.parent, report)
    ci = HostedCI(github, bool(plan.marked), report)

    def code(number, previous, failures=None):
        context = discussion.context() if number else {}
        if failures:
            context["ci_failures"] = ci.diagnostics(failures)
        job = workers.start("Coder", number, previous, github.base_sha, context)
        message = workers.finish(job)
        check_answers("Coder", message, discussion.findings)
        if number:
            discussion.verify()
        report(f"Coder-{number}", "Checking completed tasks and changed files")
        plan.verify(message["decision"])
        new = commit(workers.root, branch, previous, message["files"], message["title"])
        if number:
            github.verify(branch, previous)
        if new != previous:
            report("Publishing", new[:10])
            github.push(branch, new, previous if number else "")
        elif not number:
            raise ValueError("Coder provided no changes")
        elif failures:
            raise ValueError("Failed hosted CI needs a new revision or operator intervention")
        return new, message

    def review(number, head):
        reviews = workers.reviews(number, head, github.base_sha, discussion.context())
        github.verify(branch, head)
        report("Discussion", "Verifying findings and replies")
        remaining = discussion.review(number, head, reviews)
        return reviews, remaining

    head, initial = code(0, head)
    github.open(branch, initial)
    report("Pull request", github.url)
    offer(workers.root.parent, workers.session, workers.window, github.url, report, workers.suffix)
    for number in range(1, rounds + 1):
        github.verify(branch, head)
        report(f"Round {number} of {rounds}", f"Reviewing {head[:10]}")
        (reviews, remaining), checks = ci.during_review(head, ci_timeout, lambda: review(number, head))
        github.verify(branch, head)
        if not remaining and not checks.failures and plan.pending:
            if number == rounds:
                raise RuntimeError(f"Review limit reached before hosted CI evidence on {github.url}")
            discussion.verify()
            github.verify_remote_head(branch, head)
            count = ci.confirm(head)
            report("Hosted CI", f"Recording {count} passing checks for {head[:10]}")
            filename = plan.record(head, ci.link(head), count)
            previous = head
            head = commit(workers.root, branch, previous, [filename], "Record hosted CI verification")
            github.verify(branch, previous)
            github.push(branch, head, previous)
            github.verify(branch, head, previous=previous)
            continue
        signed = {role: discussion.sign_off(role, number, head, reviews[role])
                  for role in REVIEWERS if not checks.failures and not plan.pending
                  and reviews[role]["decision"] == "approve"}
        if not remaining and len(signed) == len(REVIEWERS):
            links = [receipt["link"] for receipt in signed.values()]
            if len(set(links)) != len(REVIEWERS):
                raise ValueError("Expected two distinct sign-offs")
            for receipt in signed.values():
                confirm(github, receipt)
            discussion.verify()
            plan.verify("ready")
            ci.confirm(head)
            github.verify(branch, head)
            github.verify_remote_head(branch, head)
            github.ready()
            github.verify(branch, head)
            discussion.verify()
            for receipt in signed.values():
                confirm(github, receipt)
            plan.verify("ready")
            count = ci.confirm(head)
            github.verify_remote_head(branch, head)
            report("Commit", head)
            for role, link in zip(REVIEWERS, links):
                report(f"{role} sign-off", link)
            report("Ready", f"Open for human review · {github.url}", "done")
            result = dict(ready_for_human_review=github.url, commit=head, sign_offs=links)
            if count:
                result["hosted_ci"] = dict(passed=count, url=ci.link(head))
            print(json.dumps(result, indent=2), flush=True)
            return
        if number == rounds:
            raise RuntimeError(f"Review limit reached on {github.url}")
        previous = head
        head, reply = code(number, previous, checks.failures)
        github.verify(branch, head, previous=previous if head != previous else None)
        discussion.coder(head, reply)
