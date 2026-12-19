"""PR-specific status checks. Only GitHub can supply hosted verification."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import re
import subprocess
from threading import Event
import time

from workspace import command


CHECKS = """
query($id: ID!, $after: String) {
  node(id: $id) {
    ... on PullRequest {
      headRefOid baseRefOid
      baseRef {
        refUpdateRule { requiredStatusCheckContexts }
        rules(first: 100) {
          pageInfo { hasNextPage }
          nodes {
            type
            parameters {
              ... on RequiredStatusChecksParameters { requiredStatusChecks { context } }
            }
          }
        }
      }
      statusCheckRollup {
        commit { oid }
        contexts(first: 100, after: $after) {
          totalCount
          pageInfo { hasNextPage endCursor }
          nodes {
            __typename
            ... on CheckRun {
              id name status conclusion detailsUrl
              isRequired(pullRequestId: $id)
            }
            ... on StatusContext {
              id context state targetUrl description
              isRequired(pullRequestId: $id)
            }
          }
        }
      }
    }
  }
}
"""


def required_names(ref):
    rule = ref["refUpdateRule"]
    names = set(rule["requiredStatusCheckContexts"]) if rule else set()
    rules = ref["rules"]
    if rules["pageInfo"]["hasNextPage"] is not False:
        raise RuntimeError("Cannot verify all branch rules for hosted CI")
    for node in rules["nodes"]:
        if node["type"] == "REQUIRED_STATUS_CHECKS":
            names.update(check["context"] for check in node["parameters"]["requiredStatusChecks"])
    return names


def read_checks(hub, head):
    """Read every page of both GitHub checks and legacy commit statuses."""
    after = total = None
    required, seen, checks = set(), set(), []
    while True:
        pr = hub.graphql(CHECKS, id=hub.node, after=after)["node"]
        if pr["headRefOid"] != head or pr["baseRefOid"] != hub.base_sha:
            raise RuntimeError(f"Hosted CI head or base changed on {hub.url}")
        required.update(required_names(pr["baseRef"]))
        rollup = pr["statusCheckRollup"]
        if rollup is None and after is None:
            return required, []
        if not rollup or rollup["commit"]["oid"] != head:
            raise RuntimeError(f"Hosted CI results are not for {head} on {hub.url}")
        page = rollup["contexts"]
        if total is not None and page["totalCount"] != total:
            raise RuntimeError("Hosted CI checks changed during pagination")
        total = page["totalCount"]
        for item in page["nodes"]:
            if item["id"] in seen or type(item["isRequired"]) is not bool:
                raise RuntimeError("Duplicate or unverifiable GitHub check")
            seen.add(item["id"])
            if item["__typename"] == "CheckRun":
                state = item["conclusion"] if item["status"] == "COMPLETED" else "PENDING"
                check = dict(name=item["name"], state=state, link=item["detailsUrl"])
            elif item["__typename"] == "StatusContext":
                check = dict(name=item["context"], state=item["state"], link=item["targetUrl"],
                             description=(item["description"] or "")[:500])
            else:
                raise RuntimeError("Unknown GitHub status type")
            check.update(required=item["isRequired"], kind=item["__typename"])
            checks.append(check)
        if page["pageInfo"]["hasNextPage"] is False:
            if len(checks) != total:
                raise RuntimeError("Incomplete hosted CI check list")
            return required, checks
        after = page["pageInfo"]["endCursor"]
        if not after or not page["nodes"] or len(checks) >= total:
            raise RuntimeError("Invalid GitHub check pagination")


@dataclass
class Snapshot:
    count: int
    waiting: list
    failures: list

    def describe(self):
        if self.failures:
            return "Failed · " + ", ".join(f["name"] for f in self.failures)
        if self.waiting:
            return "Waiting for " + ", ".join(self.waiting)
        return f"{self.count} passed" if self.count else "No required checks"


class HostedCI:
    def __init__(self, hub, marked, report):
        self.hub = hub
        self.marked = marked
        self.report = report
        self.required = set()
        self.expected = Counter()
        self.last = None

    def snapshot(self, head):
        required, checks = read_checks(self.hub, head)
        # Required contexts may not yet have any results. A matching name from
        # another app cannot stand in for GitHub's PR-specific required flag.
        self.required.update(required)
        selected = [c for c in checks if c["required"]]
        self.required.update(c["name"] for c in selected)
        waiting = sorted(self.required - {c["name"] for c in selected})
        if not self.required and self.marked:
            selected = checks
            if not checks and not self.expected:
                waiting.append("at least one reported check")
        # Preserve duplicate jobs (e.g. push and pull_request) and detect loss
        # of a previously reported check across polls, fixes and evidence commits.
        observed = Counter((c["kind"], c["name"]) for c in selected)
        self.expected |= observed
        waiting.extend(name for _, name in (self.expected - observed).elements() if name not in waiting)
        failures, unknown = [], []
        for check in selected:
            state = check["state"]
            if state in ("PENDING", "EXPECTED"):
                waiting.append(check["name"])
            elif state in ("FAILURE", "ERROR", "TIMED_OUT", "STARTUP_FAILURE"):
                failures.append(check)
            elif state != "SUCCESS":
                unknown.append(f"{check['name']} ({state})")
        if unknown and not failures:
            raise RuntimeError(f"Hosted CI needs explicit success on {head}. Inspect {self.hub.url}/checks "
                               + ", ".join(unknown))
        result = Snapshot(len(selected), waiting, failures)
        detail = f"{head[:10]} · {result.describe()}"
        if detail != self.last:
            self.report("Hosted CI", detail)
            self.last = detail
        return result

    def wait(self, head, deadline, stop):
        while not stop.is_set():
            result = self.snapshot(head)
            if result.failures or not result.waiting:
                return result
            delay = deadline - time.monotonic()
            if delay <= 0:
                raise RuntimeError(f"Hosted CI timed out on {head}. {result.describe()}. "
                                   f"Check draft triggers and permissions at {self.hub.url}/checks")
            stop.wait(min(15, delay))

    def during_review(self, head, timeout, review):
        # Wake pending polling on a reviewer error. Always take a fresh reading
        # after review, including when a check finished before review started.
        deadline = time.monotonic() + timeout
        stop = Event()
        with ThreadPoolExecutor(max_workers=1) as pool:
            monitor = pool.submit(self.wait, head, deadline, stop)
            try:
                reviews = review()
            finally:
                stop.set()
            monitor.result()
        return reviews, self.wait(head, deadline, Event())

    def link(self, head):
        return f"{self.hub.url}/checks?sha={head}"

    def confirm(self, head):
        result = self.snapshot(head)
        if result.waiting or result.failures:
            raise RuntimeError(f"Hosted CI changed on {head}. {result.describe()} · {self.hub.url}/checks")
        return result.count

    def diagnostics(self, failures):
        """Fetch limited private excerpts only for Actions jobs in this repository."""
        prefix = r"https://github\.com/" + re.escape(self.hub.repo) + r"/actions/runs/\d+/job/(\d+)"
        for check in failures[:3]:
            match = re.fullmatch(prefix, check["link"] or "", re.IGNORECASE)
            if match and check["kind"] == "CheckRun":
                try:
                    log = command(self.hub.root, "gh", "run", "view", "--repo", "github.com/" + self.hub.repo,
                                  "--job", match[1], "--log-failed", timeout=30)
                except (OSError, RuntimeError, subprocess.TimeoutExpired):
                    continue
                check["log_tail"] = log[-3000:].decode(errors="replace")
        return failures
