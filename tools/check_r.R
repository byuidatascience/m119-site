# Driver for tools/check_r.py. Do not run directly.
#
# Usage: Rscript check_r.R <dir>
# <dir> holds b000.R, b001.R, ... (one file per code block, in page order).
# Every block runs in this one R session, in order, so later blocks can use
# what earlier ones defined (as in a student's console). Each top-level
# expression runs on its own: an error stops only that expression, and
# warnings are recorded without stopping anything.
#
# Prints one tab-separated line per event:
#   @@ <block> <kind> <expression> <message-or-output>
# where kind is PARSE, ERROR, WARN or OUT (OUT = printed value, for the
# comment-number check).
#
# The driver's own variables live inside local(), so page code such as
# rm(list = ls()) cannot remove them.

pdf(NULL)
options(warn = 1, width = 200)
install.packages <- function(...) invisible(NULL)  # pages show install lines; don't run them

local({
  dir <- commandArgs(trailingOnly = TRUE)[1]
  files <- sort(list.files(dir, pattern = "^b[0-9]+\\.R$", full.names = TRUE))
  clean <- function(s) gsub("[\t\n]", " ", s)
  emit <- function(block, kind, src, msg) {
    cat("@@", block, kind, substr(clean(src), 1, 200), substr(clean(msg), 1, 600), sep = "\t")
    cat("\n")
  }
  for (f in files) {
    block <- sub("\\.R$", "", basename(f))
    exprs <- tryCatch(parse(f, keep.source = TRUE), error = function(e) e)
    if (inherits(exprs, "error")) {
      emit(block, "PARSE", "", conditionMessage(exprs))
      next
    }
    srcs <- vapply(attr(exprs, "srcref"), function(s) paste(as.character(s), collapse = " "), "")
    for (j in seq_along(exprs)) {
      withCallingHandlers(
        tryCatch({
          v <- withVisible(eval(exprs[[j]], globalenv()))
          if (v$visible) {
            out <- tryCatch(paste(utils::capture.output(print(v$value)), collapse = " "),
                            error = function(e) "")
            emit(block, "OUT", srcs[j], out)
          }
        }, error = function(e) emit(block, "ERROR", srcs[j], conditionMessage(e))),
        warning = function(w) {
          emit(block, "WARN", srcs[j], conditionMessage(w))
          invokeRestart("muffleWarning")
        },
        message = function(m) invokeRestart("muffleMessage")
      )
    }
  }
})
