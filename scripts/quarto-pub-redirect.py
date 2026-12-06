#!/usr/bin/env python3
"""Build a redirect-only copy of the blog for the retired Quarto Pub site.

The blog moved from https://uchidamizuki.quarto.pub/blog to
https://uchidamizuki.com/blog. Quarto Pub can't send HTTP redirects, so this
writes one small HTML page per page in docs/, at the same path, that points
browsers (meta refresh) and search engines (rel=canonical, noindex) at the new
URL. The RSS feeds are copied as-is: their links already use the new domain.

Usage: python scripts/quarto-pub-redirect.py OUTDIR
Then publish OUTDIR with `quarto publish quarto-pub --no-render` (see
.github/workflows/quarto-pub-redirect.yml).
"""

import html
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
NEW_BASE = "https://uchidamizuki.com/blog/"
QUARTO_PUB_ID = "3edcc7b3-63d1-4733-9aee-0ef5c380e5aa"

PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>This blog has moved / ブログは移転しました</title>
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex">
<meta http-equiv="refresh" content="0; url={url}">
</head>
<body>
<p>このブログは移転しました: <a href="{url}">{url}</a></p>
<p>This blog has moved to <a href="{url}">{url}</a>.</p>
</body>
</html>
"""


def main(outdir: str) -> None:
    out = pathlib.Path(outdir).resolve()
    if out.exists():
        shutil.rmtree(out)
    site = out / "_site"
    site.mkdir(parents=True)

    count = 0
    for page in DOCS.rglob("*.html"):
        rel = page.relative_to(DOCS).as_posix()
        url = NEW_BASE + ("" if rel == "index.html" else rel)
        target = site / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(PAGE.format(url=html.escape(url, quote=True)), encoding="utf-8")
        count += 1

    for feed in DOCS.rglob("index.xml"):
        target = site / feed.relative_to(DOCS)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(feed, target)

    (out / "_quarto.yml").write_text(
        "project:\n  type: website\n  output-dir: _site\n", encoding="utf-8"
    )
    (out / "_publish.yml").write_text(
        "- source: project\n  quarto-pub:\n"
        f"    - id: {QUARTO_PUB_ID}\n"
        "      url: 'https://uchidamizuki.quarto.pub/blog'\n",
        encoding="utf-8",
    )
    print(f"Wrote {count} redirect pages to {site}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
