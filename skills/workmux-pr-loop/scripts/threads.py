"""Match only this run's inline comments to GitHub review threads."""

import json

from team import note, require, run


QUERY = """
query($owner: String!, $repo: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      headRefOid
      reviewThreads(first: 100, after: $after) {
        totalCount
        pageInfo { hasNextPage endCursor }
        nodes {
          id isResolved viewerCanResolve
          root: comments(first: 1) { nodes { id } }
          latest: comments(last: 1) { nodes { id } }
        }
      }
    }
  }
}
"""

RESOLVE = """
mutation($thread: ID!) {
  resolveReviewThread(input: {threadId: $thread}) {
    thread { id isResolved }
  }
}
"""


def graphql(query, **variables):
    response = json.loads(run("gh", "api", "--hostname", "github.com", "graphql", "--input", "-",
                              data=json.dumps(dict(query=query, variables=variables))))
    require(not response.get("errors") and response.get("data"),
            "GitHub could not confirm review threads. Check PR access and resolution permissions")
    return response["data"]


def read(state):
    owner, repo = state["repo"].split("/")
    number = int(state["pull"].split("/")[-1])
    after = None
    cursors, ids = set(), set()
    by_root = {}
    while True:
        data = graphql(QUERY, owner=owner, repo=repo, number=number, after=after)
        pr = data["repository"]["pullRequest"]
        require(pr and pr["headRefOid"] == state["head"], "PR moved while reading review threads")
        page = pr["reviewThreads"]
        for thread in page["nodes"]:
            roots = thread["root"]["nodes"]
            require(thread["id"] and thread["id"] not in ids, "Duplicate or missing thread ID")
            ids.add(thread["id"])
            if roots:
                root = roots[0]["id"]
                require(root and root not in by_root, "Ambiguous GitHub thread root")
                by_root[root] = thread
        info = page["pageInfo"]
        if info["hasNextPage"] is False:
            require(len(ids) == page["totalCount"], "Incomplete GitHub review threads")
            return by_root
        after = info["endCursor"]
        require(after and after not in cursors, "Missing or repeated review thread cursor")
        cursors.add(after)


def verify(state, results=None):
    """Verify saved resolutions and preflight pending decisions before any writes."""
    if not state["resolved"] and not state["requests"]:
        return {}
    current = read(state)
    for item in state["resolved"]:
        thread = current.get(item["node"])
        require(thread and thread["id"] == item["thread"] and thread["isResolved"] is True,
                f"Missing or reopened {item['role']} thread. Inspect {item['url']}")
    pending = {}
    for item in state["requests"]:
        key, url = str(item["id"]), item["url"]
        thread = current.get(item["node"])
        require(thread and thread["isResolved"] is False and key not in pending,
                f"Missing, duplicate or unexpectedly closed thread. Inspect {url}")
        latest = item.get("followup_node", item["node"]) if results is None else item.get("reply_node")
        require(latest and thread["latest"]["nodes"] == [{"id": latest}],
                f"Thread changed since the last expected comment. Inspect {url}")
        if results is not None:
            decision = results[item["role"]]["threads"][key]
            if decision["action"] == "resolve":
                require(thread["viewerCanResolve"] is True, f"Cannot resolve {url}")
        pending[key] = thread["id"]
    return pending


def resolve(directory, state, item, thread_id):
    data = graphql(RESOLVE, thread=thread_id)
    receipt = data["resolveReviewThread"]["thread"]
    require(receipt and receipt["id"] == thread_id and receipt["isResolved"] is True,
            f"Unconfirmed resolution of {item['url']}")
    state["resolved"].append(dict(id=item["id"], node=item["node"], thread=thread_id,
                                  role=item["role"], url=item["url"], head=state["head"]))
    note(directory, f"{item['role']} resolved   {item['url']}")
