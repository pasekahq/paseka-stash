#!/usr/bin/env python3
"""Lint the ADRs in docs/adr and the relative links of every Markdown file.

Usage: python3 ci/adr_lint.py [REPO_ROOT]

Checks (ADR-0001):
- ADR file names are NNNN-kebab-case.md; numbers run 0001, 0002, ... without gaps.
- The first line is "# ADR-NNNN: Title" with the file's number.
- A "Status:" line is one of Proposed, Accepted, Rejected, "Superseded by ADR-NNNN"
  (the successor must exist).
- A "Date:" line holds an ISO date (YYYY-MM-DD).
- Sections "## Context", "## Decision", "## Consequences" exist, in that order.
- docs/adr/README.md lists every ADR, with the same status, and nothing else.
- Relative Markdown links in every .md file of the repository resolve.

Standard library only. Exit code 0 when clean, 1 with one line per problem otherwise.
"""

from __future__ import annotations

import datetime
import os
import re
import sys
from pathlib import Path

ADR_DIR = Path("docs/adr")
NON_ADR = {"README.md", "0000-template.md"}
NAME_RE = re.compile(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
TITLE_RE = re.compile(r"^# ADR-(\d{4}): \S.*$")
STATUS_RE = re.compile(r"^Status: (Proposed|Accepted|Rejected|Superseded by ADR-(\d{4}))\s*$")
DATE_RE = re.compile(r"^Date: (\d{4}-\d{2}-\d{2})\s*$")
SECTIONS = ("## Context", "## Decision", "## Consequences")
INDEX_ROW_RE = re.compile(r"^\|\s*\[(\d{4})\]\(([^)]+)\)\s*\|(.*)\|\s*([^|]+?)\s*\|\s*$")
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_DIRS = {".git", "target", "node_modules", "__pycache__"}


def adr_files(adr_dir: Path) -> list[Path]:
    return sorted(p for p in adr_dir.glob("*.md") if p.name not in NON_ADR)


def check_names(files: list[Path]) -> tuple[list[str], dict[int, Path]]:
    errors: list[str] = []
    by_number: dict[int, Path] = {}
    for p in files:
        m = NAME_RE.match(p.name)
        if not m:
            errors.append(f"{p}: file name is not NNNN-kebab-case.md")
            continue
        n = int(m.group(1))
        if n == 0:
            errors.append(f"{p}: number 0000 is reserved for the template")
            continue
        if n in by_number:
            errors.append(f"{p}: number {n:04d} also used by {by_number[n].name}")
            continue
        by_number[n] = p
    expected = list(range(1, len(by_number) + 1))
    if sorted(by_number) != expected:
        missing = sorted(set(expected) - set(by_number))
        errors.append(
            "ADR numbers are not contiguous from 0001"
            + (f": missing {', '.join(f'{n:04d}' for n in missing)}" if missing else "")
        )
    return errors, by_number


def parse_adr(path: Path, number: int, known: set[int]) -> tuple[list[str], str | None]:
    """Return (errors, status) for one ADR."""
    errors: list[str] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        return [f"{path}: empty file"], None
    m = TITLE_RE.match(lines[0])
    if not m:
        errors.append(f"{path}: first line must be '# ADR-{number:04d}: Title'")
    elif int(m.group(1)) != number:
        errors.append(f"{path}: title number ADR-{m.group(1)} does not match file number {number:04d}")

    status = None
    status_lines = [l for l in lines if l.startswith("Status:")]
    if len(status_lines) != 1:
        errors.append(f"{path}: expected exactly one 'Status:' line, found {len(status_lines)}")
    else:
        sm = STATUS_RE.match(status_lines[0])
        if not sm:
            errors.append(f"{path}: invalid status line {status_lines[0]!r}")
        else:
            status = sm.group(1)
            if sm.group(2) is not None:
                succ = int(sm.group(2))
                if succ == number:
                    errors.append(f"{path}: an ADR cannot supersede itself")
                elif succ not in known:
                    errors.append(f"{path}: superseded by ADR-{succ:04d}, which does not exist")

    date_lines = [l for l in lines if l.startswith("Date:")]
    if len(date_lines) != 1:
        errors.append(f"{path}: expected exactly one 'Date:' line, found {len(date_lines)}")
    else:
        dm = DATE_RE.match(date_lines[0])
        if not dm:
            errors.append(f"{path}: date must be 'Date: YYYY-MM-DD'")
        else:
            try:
                datetime.date.fromisoformat(dm.group(1))
            except ValueError:
                errors.append(f"{path}: {dm.group(1)} is not a valid date")

    positions = []
    stripped = [l.rstrip() for l in lines]
    for section in SECTIONS:
        if section not in stripped:
            errors.append(f"{path}: missing section '{section}'")
        else:
            positions.append(stripped.index(section))
    if len(positions) == len(SECTIONS) and positions != sorted(positions):
        errors.append(f"{path}: sections must appear in the order {', '.join(SECTIONS)}")
    return errors, status


def check_index(readme: Path, statuses: dict[int, str | None], by_number: dict[int, Path]) -> list[str]:
    if not readme.is_file():
        return [f"{readme}: missing ADR index"]
    errors: list[str] = []
    listed: dict[int, str] = {}
    for line in readme.read_text(encoding="utf-8").splitlines():
        m = INDEX_ROW_RE.match(line.strip())
        if not m:
            continue
        n, target, status = int(m.group(1)), m.group(2), m.group(4)
        if n in listed:
            errors.append(f"{readme}: ADR {n:04d} listed twice")
            continue
        listed[n] = status
        if n not in by_number:
            errors.append(f"{readme}: lists ADR {n:04d}, which does not exist")
            continue
        if target != by_number[n].name:
            errors.append(f"{readme}: ADR {n:04d} links to {target}, expected {by_number[n].name}")
        if statuses.get(n) is not None and status != statuses[n]:
            errors.append(f"{readme}: ADR {n:04d} has status {status!r} in the index, {statuses[n]!r} in the file")
    for n in sorted(by_number):
        if n not in listed:
            errors.append(f"{readme}: ADR {n:04d} is not listed in the index")
    return errors


def markdown_files(root: Path) -> list[Path]:
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for f in sorted(filenames):
            if f.endswith(".md"):
                out.append(Path(dirpath) / f)
    return out


def check_links(path: Path, root: Path) -> list[str]:
    errors: list[str] = []
    in_fence = False
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = re.sub(r"`[^`]*`", "", line)
        for target in LINK_RE.findall(line):
            if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
                continue
            file_part = target.split("#", 1)[0]
            if not file_part:
                continue
            resolved = (root / file_part.lstrip("/")) if file_part.startswith("/") else (path.parent / file_part)
            if not resolved.exists():
                errors.append(f"{path.relative_to(root)}:{lineno}: broken relative link {target}")
    return errors


def lint(root: Path) -> list[str]:
    adr_dir = root / ADR_DIR
    if not adr_dir.is_dir():
        return [f"{ADR_DIR}: directory missing"]
    files = adr_files(adr_dir)
    errors, by_number = check_names(files)
    statuses: dict[int, str | None] = {}
    for n, p in sorted(by_number.items()):
        errs, status = parse_adr(p, n, set(by_number))
        errors += errs
        statuses[n] = status
    errors += check_index(adr_dir / "README.md", statuses, by_number)
    for md in markdown_files(root):
        errors += check_links(md, root)
    return errors


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    errors = lint(root)
    for e in errors:
        print(e)
    if errors:
        print(f"adr_lint: {len(errors)} problem(s)")
        return 1
    print(f"adr_lint: {len(adr_files(root / ADR_DIR))} ADRs OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
