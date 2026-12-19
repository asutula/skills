"""Read GitHub's check runs and commit statuses for one immutable PR head."""

import json

from team import require, run


QUERY = """
query($owner: String!, $repo: String!, $head: GitObjectID!, $after: String) {
  repository(owner: $owner, name: $repo) {
    object(oid: $head) {
      ... on Commit {
        oid
        statusCheckRollup {
          contexts(first: 100, after: $after) {
            totalCount
            pageInfo { hasNextPage endCursor }
            nodes {
              __typename
              ... on StatusContext { context state description targetUrl }
              ... on CheckRun {
                name status conclusion detailsUrl permalink title summary
                annotations(first: 5) { nodes { path message location { start { line } } } }
              }
            }
          }
        }
      }
    }
  }
}
"""


def contexts(repo, head):
    owner, name = repo.split("/")
    variables = dict(owner=owner, repo=name, head=head)
    cursors = set()
    rows = []
    while True:
        response = json.loads(run("gh", "api", "--hostname", "github.com", "graphql",
                                  "--input", "-", data=json.dumps(dict(query=QUERY, variables=variables))))
        require(not response.get("errors"), "GitHub reported errors reading PR checks")
        commit = response["data"]["repository"]["object"]
        require(commit and commit["oid"] == head, "Cannot verify checks for the reviewed commit")
        rollup = commit["statusCheckRollup"]
        if rollup is None and not cursors:
            return []
        page = rollup["contexts"]
        rows.extend(page["nodes"])
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            require(len(rows) == page["totalCount"], "Incomplete GitHub check results")
            return rows
        cursor = info["endCursor"]
        require(cursor and cursor not in cursors, "Missing or repeated GitHub checks cursor")
        cursors.add(cursor)
        variables["after"] = cursor


def describe(row):
    if row["__typename"] == "StatusContext":
        return dict(name=row["context"], outcome=row["state"], link=row["targetUrl"],
                    summary=(row["description"] or "")[:1000])
    require(row["__typename"] == "CheckRun", "Unknown GitHub check type")
    outcome = row["conclusion"] if row["status"] == "COMPLETED" else row["status"]
    details = [dict(path=a["path"], line=a["location"]["start"]["line"], message=a["message"][:500])
               for a in ((row.get("annotations") or {}).get("nodes") or []) if a]
    return dict(name=row["name"], outcome=outcome, link=row["detailsUrl"] or row["permalink"],
                summary="\n".join(filter(None, (row.get("title"), row.get("summary"))))[:1000],
                annotations=details)


def read(state):
    report = dict(head=state["head"], passed=0, skipped=0, pending=[], failed=[])
    for row in contexts(state["repo"], state["head"]):
        item = describe(row)
        outcome = item["outcome"]
        if outcome == "SUCCESS":
            report["passed"] += 1
        elif outcome in ("SKIPPED", "NEUTRAL"):
            report["skipped"] += 1
        elif outcome in ("EXPECTED", "PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "REQUESTED"):
            report["pending"].append(item["name"])
        elif outcome in ("FAILURE", "ERROR", "CANCELLED", "TIMED_OUT", "STALE",
                         "STARTUP_FAILURE", "ACTION_REQUIRED"):
            report["failed"].append(item)
        else:
            raise ValueError(f"Unrecognized GitHub check outcome {outcome!r}")
    return report


def confirm(state):
    report = read(state)
    require(not report["pending"] and not report["failed"],
            f"GitHub checks no longer clear. Inspect {state['url']}/checks")
    return report
