#!/usr/bin/env python3
"""Lint Memex notes: frontmatter schema, internal links, body conventions."""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = (REPO_ROOT / "notes").resolve()

# Frozensets so the *_ALLOWED aliases cannot mutate the *_REQUIRED sources.
SOURCE_REQUIRED = frozenset({"type", "title", "date", "description"})
SOURCE_ALLOWED = SOURCE_REQUIRED
TOPIC_REQUIRED = frozenset({"type", "title", "description"})
TOPIC_ALLOWED = TOPIC_REQUIRED

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SOURCE_FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-[^/]+\.md$")
TOPIC_FILENAME_RE = re.compile(r"^(?!\d{4}-\d{2}-\d{2}-)[^/]+\.md$")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?(.*)", re.DOTALL)
# Markdown link: `[text](target)`. Allows one level of nested parens in target
# so links like `[X](Foo_(bar).md)` capture the full target.
LINK_RE = re.compile(r"(?<!\!)\[[^\]]*\]\(((?:[^()]|\([^()]*\))+)\)")
# Scheme requires ≥2 chars after the leading letter so Windows drive
# prefixes (`C:`) are not misclassified as a URL scheme.
EXTERNAL_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]+:", re.IGNORECASE)
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
H1_RE = re.compile(r"^\s{0,3}#\s+\S")


@dataclass
class Issue:
    path: Path
    line: int
    message: str

    def format(self) -> str:
        try:
            rel = self.path.relative_to(REPO_ROOT)
        except ValueError:
            rel = self.path
        return f"{rel}:{self.line}: {self.message}"


def parse_frontmatter(text: str) -> tuple[dict | None, str, int, str | None]:
    """Return (data, body, body_start_line, error). data is None if missing/invalid."""
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, "", 1, "missing YAML frontmatter (file must start with `---`)"
    raw = m.group(1)
    body = m.group(2)
    try:
        # PyYAML raises ValueError (not YAMLError) for impossible calendar
        # dates such as `2026-02-30`, so both are caught here.
        data = yaml.safe_load(raw)
    except (yaml.YAMLError, ValueError) as e:
        return None, "", 1, f"invalid YAML frontmatter: {e}"
    if not isinstance(data, dict):
        return None, "", 1, "frontmatter must be a mapping"
    # Layout: opening `---` (line 1) + N content lines + closing `---` + body.
    # raw has N-1 newlines for N content lines, so body starts at line N + 3.
    body_start = raw.count("\n") + 4
    return data, body, body_start, None


def _date_to_str(val: object) -> str:
    return val.isoformat() if hasattr(val, "isoformat") else str(val)


def check_frontmatter(path: Path, data: dict) -> list[Issue]:
    issues: list[Issue] = []
    note_type = data.get("type")
    if note_type not in ("source", "topic"):
        issues.append(
            Issue(path, 1, f"frontmatter `type` must be `source` or `topic`, got {note_type!r}")
        )
        return issues

    required = SOURCE_REQUIRED if note_type == "source" else TOPIC_REQUIRED
    allowed = SOURCE_ALLOWED if note_type == "source" else TOPIC_ALLOWED

    for key in sorted(required - data.keys()):
        issues.append(Issue(path, 1, f"frontmatter missing required key `{key}`"))

    for key in sorted(data.keys() - allowed):
        issues.append(Issue(path, 1, f"frontmatter has unexpected key `{key}`"))

    for key in ("title", "description"):
        if key in data and not (isinstance(data[key], str) and data[key].strip()):
            issues.append(Issue(path, 1, f"frontmatter `{key}` must be a non-empty string"))

    if note_type == "source" and "date" in data:
        if not DATE_RE.match(_date_to_str(data["date"])):
            issues.append(
                Issue(path, 1, f"frontmatter `date` must be YYYY-MM-DD, got {data['date']!r}")
            )

    return issues


def check_filename(path: Path, data: dict) -> list[Issue]:
    issues: list[Issue] = []
    name = path.name
    note_type = data.get("type")
    if note_type == "source":
        m = SOURCE_FILENAME_RE.match(name)
        if not m:
            issues.append(
                Issue(path, 1, "source filename must match `YYYY-MM-DD-<slug>.md`")
            )
            return issues
        filename_date = m.group(1)
        if "date" in data:
            fm_str = _date_to_str(data["date"])
            if fm_str != filename_date:
                issues.append(
                    Issue(
                        path,
                        1,
                        f"frontmatter `date` ({fm_str}) does not match filename date ({filename_date})",
                    )
                )
    elif note_type == "topic":
        if not TOPIC_FILENAME_RE.match(name):
            issues.append(
                Issue(path, 1, "topic filename must not start with a `YYYY-MM-DD-` prefix")
            )
    return issues


def check_body(path: Path, body: str, body_start_line: int) -> list[Issue]:
    """Check body for H1 presence and broken internal links.

    Skips lines inside fenced code blocks and strips inline code spans before
    scanning, so example markdown in documentation does not trigger findings.
    """
    issues: list[Issue] = []
    has_h1 = False
    in_fence = False
    for offset, line in enumerate(body.splitlines()):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not has_h1 and H1_RE.match(line):
            has_h1 = True
        scan_line = INLINE_CODE_RE.sub("", line)
        for match in LINK_RE.finditer(scan_line):
            target = match.group(1).strip()
            if not target or target.startswith("#"):
                continue
            if EXTERNAL_SCHEME_RE.match(target):
                continue
            target_path = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not target_path:
                continue
            resolved = (path.parent / target_path).resolve()
            if not resolved.exists():
                issues.append(
                    Issue(path, body_start_line + offset, f"broken internal link: `{target}`")
                )
    if not has_h1:
        issues.append(Issue(path, body_start_line, "missing top-level `# ` heading in body"))
    return issues


def lint_file(path: Path) -> list[Issue]:
    try:
        # utf-8-sig strips a leading BOM if present.
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        return [Issue(path, 1, f"file is not valid UTF-8: {e}")]
    # Normalize line endings so the frontmatter regex and line counts work
    # identically on CRLF-authored files.
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    data, body, body_start, err = parse_frontmatter(text)
    if err is not None or data is None:
        return [Issue(path, 1, err or "frontmatter could not be parsed")]

    issues: list[Issue] = []
    issues.extend(check_frontmatter(path, data))
    issues.extend(check_filename(path, data))
    issues.extend(check_body(path, body, body_start))
    return issues


def iter_targets(argv: list[str]) -> list[Path]:
    if not argv:
        return sorted(NOTES_DIR.rglob("*.md"))
    targets: list[Path] = []
    seen: set[Path] = set()
    for a in argv:
        if not a.endswith(".md"):
            print(f"warning: ignoring non-markdown argument: {a}", file=sys.stderr)
            continue
        resolved = Path(a).resolve()
        if resolved not in seen:
            seen.add(resolved)
            targets.append(resolved)
    return targets


def main(argv: list[str]) -> int:
    if not NOTES_DIR.is_dir():
        print(f"error: notes directory not found: {NOTES_DIR}", file=sys.stderr)
        return 2

    targets = iter_targets(argv)
    issues: list[Issue] = []
    for path in targets:
        if not path.exists():
            continue
        try:
            path.relative_to(NOTES_DIR)
        except ValueError:
            continue
        issues.extend(lint_file(path))

    for issue in issues:
        print(issue.format(), file=sys.stderr)

    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
