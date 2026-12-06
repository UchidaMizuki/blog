# This project

A bilingual (Japanese main / English secondary) Quarto blog built with
[babelquarto](https://github.com/ropensci-review-tools/babelquarto), published
via GitHub Pages at https://uchidamizuki.com/blog (the old Quarto Pub copy is
retired; see "Deployment" below).

## Writing a new post

- Japanese (main language): `posts/YYYY/MM/slug.qmd`
- English translation: `posts/YYYY/MM/slug.en.qmd`
- A post can exist in only one language; babelquarto simply omits it from the
  other language's listing.
- Front matter: always give a one- or two-sentence `description:` (it is the
  listing excerpt, the meta description and the Open Graph/Twitter card text;
  CI fails without it). `author:` comes from `posts/_metadata.yml`.
- `categories:` use a small fixed set, identical in both languages. Pick one or
  more topics — `Statistics & Math`, `Official Statistics`, `Economics`,
  `Data Wrangling`, `Visualization`, `Talks` — plus the language(s) used: `R`,
  `Python`, `Julia`. Package names go in the title/body, not categories.
- Link to other posts with `https://uchidamizuki.com/blog/...` (or a relative
  path), never the old `uchidamizuki.quarto.pub` domain.

## Rendering and publishing

All rendering happens **locally**, not in CI. This is deliberate: CI
previously re-ran `babelquarto::render_website()` on a fresh Linux checkout,
which required every R/Python/Julia package this blog has ever used to be
reinstalled there, and hit environment-parity failures that were hard to
reproduce and fix on Linux.

To publish changes:

```sh
Rscript build.R
```

`build.R` runs `babelquarto::render_website()` and then
`scripts/check-site.py` (the same check CI runs). Then commit `docs/`,
`_freeze/`, and the edited `posts/` files together, and push to `main`.

CI (`.github/workflows/check.yml`) never renders. It only checks that every
post has a rendered page in `docs/`, a freeze cache if it runs code, and a
`description:`.

### Frozen posts and front matter vs. body

Posts with code are rendered from `_freeze/`, which stores the executed
**body**. Front matter (title, description, categories, image) is read from the
`.qmd` source on every render, so editing it needs no re-execution. Editing the
**body** of a post with code does nothing until that post is re-executed
(`quarto::quarto_render()` on that file; see the freeze gotcha below).

`old-domain-links.lua` rewrites any remaining `uchidamizuki.quarto.pub/blog`
links in the output. The sources were already fixed, but the frozen bodies
still contain the old links until each post is re-executed; once that has
happened for every post the filter can be removed.

### Deployment

GitHub Pages is configured to build from `main` / `docs/` (repo Settings →
Pages), so pushing `docs/` to `main` is what actually publishes the site — no
CI step required for that part. This repo intentionally has **no `CNAME`
file** of its own: the custom domain lives on the separate
`UchidaMizuki/uchidamizuki.github.io` user-site repo (`CNAME` =
`uchidamizuki.com`), and GitHub Pages automatically extends a user site's
custom domain to project sites that don't configure their own — so this repo
ends up served at `https://uchidamizuki.com/blog` for free. Adding a `CNAME`
file here would break that inheritance by giving `blog` its own independent
domain instead.

The blog used to be published to Quarto Pub
(https://uchidamizuki.quarto.pub/blog) as well. That stopped in 2026-12: the
old site is replaced by redirect pages (each with `rel=canonical` and
`noindex`) built by `scripts/quarto-pub-redirect.py` and published by the
manual workflow `.github/workflows/quarto-pub-redirect.yml`. It only needs to
run once; afterwards the `QUARTO_PUB_AUTH_TOKEN` secret can be deleted.

## Known gotchas

### `_freeze/` cache is not always persisted by babelquarto

`babelquarto::render_website()` renders each language in a **temporary
directory** copy of the project, then copies only the rendered `docs/`
(or `docs/<lang>/`) output back — it never copies the regenerated `_freeze/`
cache back to the real project. Ordinarily this is invisible, because the next
render just finds the same (still-valid) cache already on disk and reuses it.

It becomes a problem when a post's freeze cache is genuinely missing or stale
(e.g. after renaming a `.qmd` file, or after editing its frontmatter/content).
`render_website()` will silently re-execute that post to fill the gap in its
own temp dir, then throw the regenerated cache away — so the *next* render
looks fine locally (fast, cache hit, because the temp-dir cache existed within
that one process) but the committed `_freeze/` on disk, and therefore CI/the
live site, is still missing it.

Symptom: CI fails with `Error in library(): there is no package called '...'`
on a specific post, even though that same post renders fine locally.

Fix: render that one post **directly in the real project directory**,
bypassing babelquarto's temp-dir indirection, so its freeze cache actually
lands in `_freeze/`:

```r
# main-language (ja) post — render in place directly
quarto::quarto_render("posts/YYYY/MM/slug.qmd", as_job = FALSE)

# .en.qmd post — babelquarto strips the language suffix before rendering,
# so temporarily rename it to the bare name, render, then move the
# resulting freeze dir to the .en-suffixed name:
#   1. rename slug.en.qmd -> slug.qmd (after moving any existing slug.qmd
#      and _freeze/.../slug/ aside)
#   2. quarto::quarto_render("posts/YYYY/MM/slug.qmd", as_job = FALSE)
#   3. rename slug.qmd back to slug.en.qmd
#   4. rename _freeze/.../slug/ -> _freeze/.../slug.en/
#   5. restore the original slug.qmd and its _freeze/.../slug/ from backup
```

Then run `babelquarto::render_website()` once more to regenerate correct
`docs/` output for the whole site using the now-valid cache, and verify with a
quick scan for `processing file:` in the render log (a cache hit produces no
such line — if it's still there after the second run, something is still
wrong).

### R `arrow` + Python `pyarrow` can't share a process on Windows

Loading R's `arrow` package and importing Python's `pyarrow` (e.g. via
`reticulate` from a chunk that uses `pandas.read_parquet`) in the *same*
process fails with a DLL symbol collision on Windows
(see apache/arrow#40073). It surfaces as an `ImportError: DLL load failed`
when importing `pyarrow.parquet`'s compiled `lib`, not necessarily a crash.

Workaround: run the Python/pyarrow side in an isolated subprocess via
`callr::r()`, e.g.:

```r
callr::r(function() {
  reticulate::use_python("D:/uchid/Documents/.virtualenvs/r-reticulate/Scripts/python.exe", required = TRUE)
  builtins <- reticulate::import_builtins(convert = FALSE)
  pd <- reticulate::import("pandas", convert = FALSE)
  df <- pd$read_parquet("some.parquet")
  as.character(builtins$repr(df))  # keep the return value simple/serializable
})
```

Returning simple values (strings, not live Python object proxies) avoids
serialization issues across the callr process boundary. See
`posts/2022/06/use-parquet-instead-of-csv.en.qmd` for a worked example, paired
with a plain (non-executed) ` ```python ` fence just above it so the reader
still sees idiomatic Python source.

### Julia

Use `juliaup default <channel>`, not `juliaup override set <channel>` — the
override only applies to the literal directory it's run in, and does not
propagate into babelquarto's temp-directory copies used for the English
render pass.

Julia packages must be installed into the **project-local** environment
(`Project.toml`/`Manifest.toml` at the repo root), not the global environment,
since QuartoNotebookRunner resolves packages relative to the project:

```
julia --project=. -e 'import Pkg; Pkg.add(["JuMP", "Ipopt"])'
```

### Python

The Python venv reticulate uses is pinned by a project-level `.Renviron`
(gitignored) via `RETICULATE_PYTHON`. Manage it with `uv`:

```
uv venv --python 3.12 <path from .Renviron>
uv pip install --python <path> -r requirements.txt
```
