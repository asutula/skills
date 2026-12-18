"""Route reviewer findings and verify the run's own GitHub conversations."""

import json

from findings import check_answers, target


THREADS = """
query($id: ID!, $after: String) {
  node(id: $id) {
    ... on PullRequest {
      reviewThreads(first: 50, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved isOutdated path subjectType
          comments(first: 100) { totalCount nodes { id body url } }
        }
      }
    }
  }
}
"""
RESOLVE = """
mutation($id: ID!) {
  resolveReviewThread(input: {threadId: $id}) { thread { id isResolved } }
}
"""


def clean(body):
    return body.replace("\r\n", "\n").strip()


def publish(hub, body, *, head=None, anchor=None, parent=None):
    """Keep the expected text and identity independent of GitHub's response."""
    if parent:
        path = f"/pulls/{hub.number}/comments/{parent}/replies"
        posted = hub.api(path, body=body)
    elif anchor:
        posted = hub.api(f"/pulls/{hub.number}/comments", commit_id=head, body=body, **anchor)
    else:
        posted = hub.api(f"/issues/{hub.number}/comments", body=body)
    native = bool(parent or anchor)
    number = int(posted["id"])
    fragment = "discussion_r" if native else "issuecomment-"
    link = f"{hub.url}#{fragment}{number}"
    print(f"{body.splitlines()[0]} {link}", flush=True)
    receipt = dict(id=number, link=link, body=body)
    if native:
        receipt["node"] = posted["node_id"]
    if posted["html_url"] != link:
        raise RuntimeError(f"Unexpected comment link for {link}")
    saved = confirm(hub, receipt)
    if parent and saved.get("in_reply_to_id") != parent:
        raise RuntimeError(f"Unexpected reply parent for {link}")
    if anchor:
        # The GraphQL thread carries the authoritative LINE or FILE subject.
        matches = (saved.get("original_commit_id") == head and not saved.get("in_reply_to_id")
                   and all(saved.get(k) == value for k, value in anchor.items() if k != "subject_type"))
        if not matches:
            raise RuntimeError(f"Unexpected review target at {link}")
    return receipt


def confirm(hub, receipt):
    resource = "pulls" if "node" in receipt else "issues"
    saved = hub.api(f"/{resource}/comments/{receipt['id']}")
    if (saved["id"] != receipt["id"] or saved["html_url"] != receipt["link"]
            or clean(saved["body"]) != clean(receipt["body"])
            or ("node" not in receipt and not saved["issue_url"].endswith(f"/issues/{hub.number}"))
            or ("node" in receipt and saved["node_id"] != receipt["node"])):
        raise RuntimeError(f"Could not confirm comment at {receipt['link']}")
    return saved


def thread_map(hub):
    """Index by root node, not a mutable line number or a comment author's login."""
    result = {}
    after = None
    seen = set()
    while True:
        page = hub.graphql(THREADS, id=hub.node, after=after)["node"]["reviewThreads"]
        for thread in page["nodes"]:
            comments = thread["comments"]["nodes"]
            if comments:
                result[comments[0]["id"]] = thread
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            return result
        if not info["endCursor"] or info["endCursor"] in seen:
            raise RuntimeError("Could not paginate GitHub threads")
        after = info["endCursor"]
        seen.add(after)


class Discussion:
    def __init__(self, hub, directory, report):
        self.hub = hub
        self.path = directory / "discussion.json"
        self.report = report
        self.findings = {}
        self.approvals = []

    def context(self):
        return dict(findings=self.findings, approvals=self.approvals)

    def save(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.context(), indent=2) + "\n")
        temp.replace(self.path)

    def verify(self):
        """Ignore unrelated threads. A reply from outside the run requires inspection."""
        threads = None
        for key, item in self.findings.items():
            history = item["comments"]
            if item["scope"] == "pr":
                for receipt in history:
                    confirm(self.hub, receipt)
                continue
            if threads is None:
                threads = thread_map(self.hub)
            thread = threads.get(history[0]["node"])
            if not thread or thread["isResolved"] is not (item["status"] == "resolved"):
                raise RuntimeError(f"Missing or unexpected resolution for {key}")
            subject = "FILE" if item["scope"] == "file" else "LINE"
            if (item.get("thread", thread["id"]) != thread["id"]
                    or thread["subjectType"] != subject or thread["path"] != item["anchor"]["path"]):
                raise RuntimeError(f"Thread changed for {key}")
            item["thread"] = thread["id"]
            item["outdated"] = thread["isOutdated"]
            current = thread["comments"]
            expected = [(c["node"], c["link"], clean(c["body"])) for c in history]
            actual = [(c["id"], c["url"], clean(c["body"])) for c in current["nodes"]]
            if current["totalCount"] != len(history) or actual != expected:
                raise RuntimeError(f"Discussion changed for {key}. Inspect {history[0]['link']}")
        self.save()

    def start(self, key, owner, head, finding):
        anchor = target(finding)
        scope = finding["scope"]
        label = "PR-wide" if scope == "pr" else f"{scope} · {finding['path']}"
        body = f"**{owner} agent · {key} · {label}**\n\nCommit `{head}`\n\n{finding['body']}"
        root = publish(self.hub, body, head=head, anchor=anchor)
        self.findings[key] = dict(owner=owner, status="open", scope=scope, anchor=anchor,
                                  commit=head, comments=[root])
        self.save()
        self.report(key, f"Open · {label} · {root['link']}")

    def reply(self, role, head, answer):
        key = answer["id"]
        item = self.findings[key]
        root = item["comments"][0]
        native = item["scope"] != "pr"
        label = {"resolve": "VERIFIED" if native else "RESOLVED",
                 "keep_open": "STILL OPEN", "reply": "REPLY"}[answer.get("action", "reply")]
        reference = key if native else f"[{key}]({root['link']})"
        body = f"**{role} agent · {label} · {reference}**\n\nCommit `{head}`\n\n{answer['body']}"
        receipt = publish(self.hub, body, parent=root["id"] if native else None)
        item["comments"].append(receipt)
        self.save()
        self.report(key, f"{role} · {label} · {receipt['link']}")

    def coder(self, head, message):
        for answer in message["replies"]:
            self.reply("Coder", head, answer)
        self.verify()

    def review(self, number, head, reviews):
        for role, message in reviews.items():
            check_answers(role, message, self.findings)
        self.verify()
        closing = []
        for role, message in reviews.items():
            for answer in message["replies"]:
                self.reply(role, head, answer)
                if answer["action"] == "resolve":
                    closing.append(answer["id"])
            for index, finding in enumerate(message["findings"], 1):
                self.start(f"{role}-{number}-{index}", role, head, finding)
        self.verify()
        for key in closing:
            item = self.findings[key]
            if item["scope"] != "pr":
                data = self.hub.graphql(RESOLVE, id=item["thread"])
                thread = data["resolveReviewThread"]["thread"]
                if thread["id"] != item["thread"] or thread["isResolved"] is not True:
                    raise RuntimeError(f"Could not resolve {key}")
            item["status"] = "resolved"
            self.save()
        if closing:
            self.verify()
            for key in closing:
                self.report(key, f"Resolved · {self.findings[key]['comments'][0]['link']}")
        count = sum(f["status"] == "open" for f in self.findings.values())
        self.report("Findings", f"{count} open · {len(self.findings) - count} resolved")
        return count

    def sign_off(self, role, number, head, message):
        body = f"**{role} agent · APPROVE · round {number}**\n\nCommit `{head}`\n\n{message['body']}"
        receipt = publish(self.hub, body)
        self.approvals.append(receipt)
        self.save()
        return receipt
