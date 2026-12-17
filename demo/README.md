# Count review findings

Run this example from the repository root. The script reads one JSON snapshot
from standard input and counts each finding by its status. It ignores comments
and approvals.

```sh
python3 demo/review_tally.py <<'JSON'
{
  "findings": {
    "A": {"status": "open", "comments": [{"body": "Check the date."}]},
    "B": {"status": "resolved"},
    "C": {"status": "open"}
  },
  "approvals": [{"body": "Looks good."}]
}
JSON
```

Expected output

```text
2 open, 1 resolved
```
