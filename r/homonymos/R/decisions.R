.decision_fields <- c("a", "b", "decision", "note", "by", "when")
.decisions <- c("same", "different", "unsure")

.check_decisions <- function(d, where = "") {
  if (!all(c("a", "b", "decision") %in% names(d)))
    .input_error(sprintf("%sa decisions log needs the columns a, b, decision; found %s",
                         where, paste(names(d), collapse = ", ")))
  for (f in setdiff(.decision_fields, names(d))) d[[f]] <- rep("", nrow(d))
  d <- d[, .decision_fields, drop = FALSE]
  for (f in .decision_fields) d[[f]] <- trimws(as.character(d[[f]]))
  bad <- which(!d$decision %in% .decisions)
  if (length(bad))
    .input_error(sprintf("%srow %d: decision must be one of %s, not '%s'", where, bad[1],
                         paste(.decisions, collapse = ", "), d$decision[bad[1]]))
  d
}

#' Read the reviewer's decisions log
#'
#' A log is a CSV with columns `a`, `b`, `decision` (`same`, `different` or `unsure`)
#' and, optionally, `note`, `by` and `when`. It is append-only: a changed mind is a new
#' line, and the last line on a pair counts. A missing file is an empty log.
#'
#' @param path The CSV file.
#' @return A data frame with the six columns.
#' @export
hm_read_decisions <- function(path) {
  empty <- as.data.frame(stats::setNames(rep(list(character()), 6), .decision_fields))
  if (!file.exists(path)) return(empty)
  d <- read.csv(path, colClasses = "character", fileEncoding = "UTF-8-BOM", na.strings = character(0),
                check.names = FALSE)
  .check_decisions(d, sprintf("%s: ", path))
}
