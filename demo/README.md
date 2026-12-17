# Count review findings

Run these examples from the repository root. The script reads one JSON snapshot
from standard input and counts each finding by its status. It ignores comments
and approvals.

## Mixed findings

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

## Empty findings

```sh
python3 demo/review_tally.py <<'JSON'
{"findings": {}}
JSON
```

Expected output

```text
0 open, 0 resolved
```
