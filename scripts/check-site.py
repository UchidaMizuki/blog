#!/usr/bin/env python3
"""Pre-publish consistency checks for the rendered blog.

Rendering happens locally (see AGENTS.md), so CI cannot rebuild the site. What
it can do is catch the mistakes that local rendering tends to leave behind:

- a post with no rendered page in docs/ (forgot to render or to commit docs/)
- a post with executable code but no freeze cache in _freeze/ (the babelquarto
  temp-dir problem described in AGENTS.md)
- a post without a `description:` (used for the listing, meta description and
  Open Graph cards)

Exits non-zero if any problem is found. Run locally with `python scripts/check-site.py`.
"""

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / "posts"
DOCS = ROOT / "docs"
FREEZE = ROOT / "_freeze"

CODE_CHUNK = re.compile(r"^```\{(r|python|julia)\b", re.MULTILINE)
FRONT_MATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)


def main() -> int:
    problems = []
    for qmd in sorted(POSTS.rglob("*.qmd")):
        rel = qmd.relative_to(ROOT)
        if "drafts" in rel.parts:
            continue
        text = qmd.read_text(encoding="utf-8")
        fm = FRONT_MATTER.match(text)
        if fm and re.search(r"^draft:\s*true\s*$", fm.group(1), re.MULTILINE):
            continue

        is_en = qmd.name.endswith(".en.qmd")
        stem = qmd.name[: -len(".en.qmd")] if is_en else qmd.stem
        rel_dir = qmd.parent.relative_to(ROOT)

        html = (DOCS / "en" if is_en else DOCS) / rel_dir / f"{stem}.html"
        if not html.exists():
            problems.append(f"{rel}: no rendered page at {html.relative_to(ROOT)}")

        if CODE_CHUNK.search(text):
            freeze_name = f"{stem}.en" if is_en else stem
            freeze = FREEZE / rel_dir / freeze_name / "execute-results" / "html.json"
            if not freeze.exists():
                problems.append(f"{rel}: no freeze cache at {freeze.relative_to(ROOT)}")

        if not fm or not re.search(r"^description:\s*\S", fm.group(1), re.MULTILINE):
            problems.append(f"{rel}: missing `description:` in front matter")

    for p in problems:
        print(f"::error::{p}" if "GITHUB_ACTIONS" in os.environ else p)
    print(f"{len(problems)} problem(s) found.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
