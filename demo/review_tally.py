"""Count findings by status in a JSON discussion snapshot from stdin."""

from collections import Counter
import json
import sys


def main():
    findings = json.load(sys.stdin)["findings"]
    counts = Counter(finding["status"] for finding in findings.values())
    print(f"{counts['open']} open, {counts['resolved']} resolved")


if __name__ == "__main__":
    main()
