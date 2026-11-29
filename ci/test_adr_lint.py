"""Unit tests for ci/adr_lint.py. Run: python3 -m unittest discover -s ci -p 'test_*.py'"""

import tempfile
import textwrap
import unittest
from pathlib import Path

import adr_lint


def adr(number: int, status: str = "Proposed", date: str = "2026-11-29", title: str | None = None,
        sections=("## Context", "## Decision", "## Consequences"), extra: str = "") -> str:
    head = title if title is not None else f"# ADR-{number:04d}: Example decision {number}"
    body = "\n\n".join(f"{s}\nText." for s in sections)
    return f"{head}\n\nStatus: {status}\nDate: {date}\n\n{body}\n{extra}"


class Repo:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "docs/adr").mkdir(parents=True)

    def write(self, rel: str, text: str) -> None:
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text), encoding="utf-8")

    def index(self, rows: list[tuple[int, str, str]]) -> None:
        lines = ["# ADRs", "", "| ADR | Title | Status |", "|---|---|---|"]
        lines += [f"| [{n:04d}]({name}) | Title {n} | {status} |" for n, name, status in rows]
        self.write("docs/adr/README.md", "\n".join(lines) + "\n")

    def lint(self) -> list[str]:
        return adr_lint.lint(self.root)

    def close(self):
        self._tmp.cleanup()


class AdrLintTest(unittest.TestCase):
    def setUp(self):
        self.repo = Repo()
        self.addCleanup(self.repo.close)

    def good(self, n=2):
        rows = []
        for i in range(1, n + 1):
            name = f"{i:04d}-decision-{i}.md"
            self.repo.write(f"docs/adr/{name}", adr(i))
            rows.append((i, name, "Proposed"))
        self.repo.index(rows)
        return rows

    def assertOneError(self, needle: str):
        errors = self.repo.lint()
        self.assertTrue(any(needle in e for e in errors), f"no error with {needle!r} in {errors}")

    def test_clean_repo_passes(self):
        self.good()
        self.repo.write("docs/adr/0000-template.md", "# ADR-NNNN: Title\n")
        self.assertEqual(self.repo.lint(), [])

    def test_bad_file_name(self):
        self.good()
        self.repo.write("docs/adr/0003_Bad_Name.md", adr(3))
        self.assertOneError("not NNNN-kebab-case.md")

    def test_gap_in_numbers(self):
        rows = self.good()
        self.repo.write("docs/adr/0004-later.md", adr(4))
        self.repo.index(rows + [(4, "0004-later.md", "Proposed")])
        self.assertOneError("missing 0003")

    def test_numbers_must_start_at_one(self):
        self.repo.write("docs/adr/0002-only.md", adr(2))
        self.repo.index([(2, "0002-only.md", "Proposed")])
        self.assertOneError("not contiguous from 0001")

    def test_title_line(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, title="# 0001. Old style"))
        self.repo.index([(1, "0001-a.md", "Proposed")])
        self.assertOneError("first line must be")

    def test_title_number_mismatch(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, title="# ADR-0007: Wrong"))
        self.repo.index([(1, "0001-a.md", "Proposed")])
        self.assertOneError("does not match file number")

    def test_invalid_status(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, status="Draft"))
        self.repo.index([(1, "0001-a.md", "Draft")])
        self.assertOneError("invalid status line")

    def test_superseded_needs_existing_successor(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, status="Superseded by ADR-0009"))
        self.repo.index([(1, "0001-a.md", "Superseded by ADR-0009")])
        self.assertOneError("does not exist")

    def test_superseded_ok(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, status="Superseded by ADR-0002"))
        self.repo.write("docs/adr/0002-b.md", adr(2, status="Accepted"))
        self.repo.index([(1, "0001-a.md", "Superseded by ADR-0002"), (2, "0002-b.md", "Accepted")])
        self.assertEqual(self.repo.lint(), [])

    def test_date_format_and_validity(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, date="29.11.2026"))
        self.repo.write("docs/adr/0002-b.md", adr(2, date="2026-02-30"))
        self.repo.index([(1, "0001-a.md", "Proposed"), (2, "0002-b.md", "Proposed")])
        errors = self.repo.lint()
        self.assertTrue(any("YYYY-MM-DD" in e for e in errors), errors)
        self.assertTrue(any("not a valid date" in e for e in errors), errors)

    def test_missing_section(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, sections=("## Context", "## Decision")))
        self.repo.index([(1, "0001-a.md", "Proposed")])
        self.assertOneError("missing section '## Consequences'")

    def test_section_order(self):
        self.repo.write("docs/adr/0001-a.md", adr(1, sections=("## Decision", "## Context", "## Consequences")))
        self.repo.index([(1, "0001-a.md", "Proposed")])
        self.assertOneError("in the order")

    def test_adr_missing_from_index(self):
        self.repo.write("docs/adr/0001-a.md", adr(1))
        self.repo.index([])
        self.assertOneError("not listed in the index")

    def test_index_status_mismatch(self):
        self.repo.write("docs/adr/0001-a.md", adr(1))
        self.repo.index([(1, "0001-a.md", "Accepted")])
        self.assertOneError("in the index")

    def test_index_lists_unknown_adr(self):
        self.good(1)
        self.repo.index([(1, "0001-decision-1.md", "Proposed"), (2, "0002-ghost.md", "Proposed")])
        self.assertOneError("which does not exist")

    def test_broken_relative_link(self):
        self.good(1)
        self.repo.write("README.md", "See [ADRs](docs/adr/README.md) and [gone](docs/nope.md).\n")
        errors = self.repo.lint()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("docs/nope.md", errors[0])

    def test_links_ignored_in_code_and_external(self):
        self.good(1)
        self.repo.write(
            "README.md",
            "[web](https://example.org) [anchor](#top) `[x](missing.md)`\n"
            "```\n[y](missing.md)\n```\n[ok](docs/adr/0001-decision-1.md#context)\n",
        )
        self.assertEqual(self.repo.lint(), [])


if __name__ == "__main__":
    unittest.main()
