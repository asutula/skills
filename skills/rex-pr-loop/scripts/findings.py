"""Worker output contracts and rules for individual review findings."""


def records(**fields):
    item = dict(type="object", properties=fields, required=list(fields), additionalProperties=False)
    return dict(type="array", items=item)


TEXT = {"type": "string"}
NUMBER = {"type": "integer"}
FINDINGS = records(scope=dict(type="string", enum=["line", "range", "file", "pr"]),
                   path=TEXT, side=dict(type="string", enum=["LEFT", "RIGHT", "NONE"]),
                   start_line=NUMBER, line=NUMBER, body=TEXT)
CODER_REPLIES = records(id=TEXT, body=TEXT)
VERDICTS = records(id=TEXT, body=TEXT, action=dict(type="string", enum=["resolve", "keep_open"]))


def target(finding):
    """Return just the anchor fields accepted by GitHub's review comment API."""
    scope, path, side = finding["scope"], finding["path"], finding["side"]
    first, last = finding["start_line"], finding["line"]
    if scope == "pr" and (path, side, first, last) == ("", "NONE", 0, 0):
        return {}
    if path.strip() and not set(path.split("/")) & {"", ".", ".."} and "\0" not in path:
        if scope == "file" and (side, first, last) == ("NONE", 0, 0):
            return dict(path=path, subject_type="file")
        if side in ("LEFT", "RIGHT") and last > 0:
            if scope == "line" and first == 0:
                return dict(path=path, side=side, line=last)
            if scope == "range" and 0 < first < last:
                return dict(path=path, side=side, start_side=side, start_line=first, line=last)
    raise ValueError(f"Invalid {scope} target at {path} {side} {first}-{last}")


def validate_records(items, schema):
    fields = schema["items"]["properties"]
    if not isinstance(items, list):
        raise ValueError("Expected an array of findings or replies")
    for item in items:
        if not isinstance(item, dict) or item.keys() != fields.keys():
            raise ValueError("Invalid finding or reply fields")
        for key, rule in fields.items():
            expected = int if rule["type"] == "integer" else str
            if type(item[key]) is not expected or ("enum" in rule and item[key] not in rule["enum"]):
                raise ValueError(f"Invalid {key} in finding or reply")
        if not item["body"].strip():
            raise ValueError("Empty finding or reply")
        if "scope" in item:
            target(item)


def check_answers(role, message, findings):
    """Check the entire turn before any commit or GitHub write."""
    expected = {key for key, item in findings.items()
                if item["status"] == "open" and (role == "Coder" or item["owner"] == role)}
    ids = [reply["id"] for reply in message["replies"]]
    if len(ids) != len(expected) or set(ids) != expected:
        raise ValueError(f"{role} must answer each of {sorted(expected)} exactly once, got {ids}")
    if role != "Coder":
        outstanding = message["findings"] or any(r["action"] == "keep_open" for r in message["replies"])
        required = "request_changes" if outstanding else "approve"
        if message["decision"] != required:
            raise ValueError(f"{role} decision conflicts with findings. Expected {required}")
