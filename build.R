#!/usr/bin/env Rscript
# Build the blog (both languages) into docs/, then run the same checks as CI.
#
#   Rscript build.R
#
# Afterwards commit docs/, _freeze/ and the edited posts/ files together and
# push to main; GitHub Pages serves docs/ (see AGENTS.md).

babelquarto::render_website()

python <- Filter(nzchar, Sys.which(c("py", "python3", "python")))[1]
if (is.na(python)) {
  warning("Python not found; skipped scripts/check-site.py (CI will still run it).")
} else {
  args <- c(if (basename(python) %in% c("py", "py.exe")) "-3", "scripts/check-site.py")
  status <- system2(python, args)
  if (status != 0) stop("scripts/check-site.py found problems (see above).")
}

message("Built docs/ (ja) and docs/en/ (en). Commit docs/, _freeze/ and posts/, then push.")
