"""Validate local Markdown links and the stability of active change references."""

from html import unescape
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN = (".md", ".markdown")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`)(.*?)(?<!`)\1(?!`)")
DESTINATION = re.compile(
    r"(?<!\\)(?:\[[^\]\n]*\]\(|^ {0,3}\[(?!\^)[^\]\n]+\]:)[ \t]*(?:\n[ \t]*)?"
    r"(?:<([^>\n]+)>|((?:\\.|[^\s()<>\\]|\([^\s()]*\))+))", re.M
)


def prose(page):
    fence = None
    for line in page.read_text(encoding="utf-8").splitlines():
        if fence:
            if fence.fullmatch(line):
                fence = None
        elif match := FENCE.match(line):
            marker = match[1]
            fence = re.compile(r" {0,3}" + marker + marker[0] + r"*[ \t]*")
        else:
            yield line
            continue
        yield ""


def heading_ids(page):
    anchors = set()
    previous = ""
    for line in prose(page):
        anchors.update(re.findall(r'<a\s+(?:id|name)=["\']([^"\']+)["\']', line, re.I))
        heading = re.match(r"^ {0,3}#{1,6}\s+(.+)", line)
        if heading:
            title = re.sub(r"\s+#+\s*$", "", heading[1])
        elif previous and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            title = previous
        else:
            previous = line.strip()
            continue
        previous = ""
        title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", title)
        title = INLINE_CODE.sub(r"\2", re.sub(r"<[^>]+>", "", title))
        base = re.sub(r"[^\w -]", "", unescape(title).strip().lower()).replace(" ", "-")
        slug = base
        count = 0
        while slug in anchors:
            count += 1
            slug = f"{base}-{count}"
        anchors.add(slug)
    return anchors


def moves_together(change, page, path):
    if path.is_absolute():
        return False
    target = page.parent
    for part in path.parts:
        if part == ".." and target == change:
            return False
        target = target.parent if part == ".." else target / part
    return target.resolve().is_relative_to(change.resolve())


def link_problem(root, page, destination, headings, change):
    url = urlsplit(unescape(destination))
    if url.scheme or url.netloc:
        return
    path = PurePosixPath(unquote(url.path).replace("\\", "/"))
    if change:
        if page.is_relative_to(change / "specs"):
            return "spec deltas also move into published specs. Use a stable ID or plain repository path"
        if not moves_together(change, page, path):
            return "target leaves the change. Use a stable ID or plain repository path in backticks"

    if path.is_absolute():
        target = root.joinpath(*path.parts[1:])
    else:
        target = page.parent / path if url.path else page
    target = target.resolve()
    if not target.is_relative_to(root):
        return "target outside the repository"
    if not target.exists():
        return "missing target"
    if url.fragment and target.is_file() and target.suffix.lower() in MARKDOWN:
        if target not in headings:
            headings[target] = heading_ids(target)
        if unquote(url.fragment) not in headings[target]:
            return "missing heading"


def check_pages(root, pages, change=None):
    headings = {}
    errors = []
    for page in pages:
        body = "\n".join(INLINE_CODE.sub("code", line) for line in prose(page))
        for match in DESTINATION.finditer(body):
            destination = match[1] or match[2]
            try:
                reason = link_problem(root, page, destination, headings, change)
            except (ValueError, OSError, RuntimeError) as error:
                reason = str(error)
            if reason:
                line = body.count("\n", 0, match.start()) + 1
                errors.append(f"{page.relative_to(root)}:{line}: {destination} ({reason})")
    if errors:
        raise ValueError("\n".join(errors))


def check_links(change):
    pages = sorted(p for p in change.rglob("*") if p.suffix.lower() in MARKDOWN and p.is_file())
    check_pages(change.parents[2], pages, change)


def unversioned_pages(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {".git", "node_modules", ".venv", "__pycache__"}]
        for name in files:
            if Path(name).suffix.lower() in MARKDOWN:
                yield Path(folder) / name


def maintained_pages(root):
    if (root / ".git").exists():
        files = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard",
             "--", ":(icase)*.md", ":(icase)*.markdown"], cwd=root,
        )
        paths = (root / os.fsdecode(name) for name in files.split(b"\0") if name)
    else:
        paths = unversioned_pages(root)
    starter = (root / "distribution/policy.yaml").is_file() and not (root / ".copier-answers.yml").is_file()
    for page in paths:
        if page.is_relative_to(root / "sources"):
            continue
        if starter and page.is_relative_to(root / "distribution/seed"):
            continue
        if page.is_file() and page.resolve().is_relative_to(root):
            yield page


def check_repository(root):
    check_pages(root, sorted(maintained_pages(root)))


if __name__ == "__main__":
    try:
        check_repository(ROOT)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Documentation link check failed:\n{error}")
