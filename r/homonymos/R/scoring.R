# Internal: score two prepared records (lists holding the fields and their keys).
# Returns NULL, or list(points, kinds, texts, ppoints); one code path for all callers.
.score <- function(a, b, s) {
  pts <- integer()
  kind <- character()
  text <- character()
  add <- function(p, k, t) {
    pts[length(pts) + 1L] <<- as.integer(p)
    kind[length(kind) + 1L] <<- k
    text[length(text) + 1L] <<- t
  }
  if (nzchar(a$.k) && a$.k == b$.k) {
    if (a$.p == b$.p) add(4, "same name", sprintf("same name (%s)", a$name))
    else add(3, "same name in two spellings", sprintf("same name in two spellings (%s / %s)", a$name, b$name))
  } else if (nzchar(a$.k) && nzchar(b$.k) && hm_jaro_winkler(a$.k, b$.k) >= s$similar) {
    add(1, "similar names", sprintf("similar names (%s / %s)", a$name, b$name))
  } else {
    return(NULL)
  }
  if (nzchar(a$patronym) && nzchar(b$patronym)) {
    if (a$.pk == b$.pk) add(4, "same father's name", sprintf("same father's name (%s)", a$patronym))
    else if (hm_jaro_winkler(a$.pk, b$.pk) >= s$similar)
      add(1, "similar father's names", sprintf("similar father's names (%s / %s)", a$patronym, b$patronym))
    else add(-6, "different father's names", sprintf("different father's names (%s / %s)", a$patronym, b$patronym))
  }
  if (nzchar(a$place) && nzchar(b$place)) {
    if (a$.lk == b$.lk) add(2, "same place", sprintf("same place (%s)", a$place))
    else add(-1, "different places", sprintf("different places (%s / %s)", a$place, b$place))
  }
  if (!is.na(a$date_from) && !is.na(b$date_from)) {
    gap <- max(a$date_from, b$date_from) - min(a$date_to, b$date_to)
    if (gap <= 0) add(2, "dates overlap", "dates overlap")
    else if (gap <= s$generation)
      add(0, "dates within one life", sprintf("dates %d years apart, within one life", gap))
    else if (gap > s$lifespan)
      add(-8, "dates too far apart for one life", sprintf("dates %d years apart, too far for one life", gap))
    else add(-4, "dates a generation or more apart", sprintf("dates %d years apart, a generation or more", gap))
  }
  if (nzchar(a$role) && nzchar(b$role) && a$.rk == b$.rk)
    add(1, "same role", sprintf("same role (%s)", a$role))
  if (nzchar(a$source) && nzchar(b$source) && tolower(trimws(a$source)) == tolower(trimws(b$source)))
    add(-6, "same source",
        sprintf("both in the same source (%s): two entries in one text are usually two people", a$source))
  list(points = sum(pts), evidence = list(points = pts, kind = kind, text = text))
}

.prepare <- function(recs, s) {
  keys <- list(.k = hm_key(recs$name, s$rules), .p = hm_plain(recs$name),
               .pk = hm_key(recs$patronym, s$rules), .lk = hm_key(recs$place, s$rules),
               .rk = hm_key(recs$role, "plain"))
  base <- recs[, .fields, drop = FALSE]
  lapply(seq_len(nrow(recs)), function(i) c(as.list(base[i, ]), lapply(keys, `[[`, i)))
}

.band <- function(points, kinds, s) {
  if (points >= s$likely) {
    name <- any(kinds %in% c("same name", "same name in two spellings"))
    if (name && "same father's name" %in% kinds) "likely" else "possible"
  } else if (points >= s$possible) {
    "possible"
  } else {
    "unlikely"
  }
}

.reasons <- function(ev) paste(sprintf("%+d %s", ev$points, ev$text), collapse = "; ")

#' Score two attestations as possibly one person
#'
#' Each pair is scored by a fixed list of evidence, each item with its points and a
#' sentence that says why:
#'
#' | Evidence | Points |
#' | --- | --- |
#' | same name as written / two spellings / similar | +4 / +3 / +1 |
#' | same father's name / similar / different | +4 / +1 / -6 |
#' | same place / different place | +2 / -1 |
#' | dates overlap / within one generation | +2 / 0 |
#' | dates a generation apart / beyond a life | -4 / -8 |
#' | same role | +1 |
#' | same source | -6 |
#'
#' Names that are neither the same nor similar are not scored at all.
#'
#' @param a,b One-row data frames from [hm_records()] or [hm_read()].
#' @param s Settings from [hm_settings()].
#' @return `NULL` if the names differ; otherwise an object of class `hm_score`: a list
#'   with `points` (the total) and `evidence` (a data frame of `points`, `kind`, `text`).
#' @examples
#' recs <- hm_read(system.file("extdata", "attestations.csv", package = "homonymos"))
#' sc <- hm_score_pair(recs[1, ], recs[2, ])
#' hm_reasons(sc)
#' hm_band(sc)
#' @export
hm_score_pair <- function(a, b, s = hm_settings()) {
  p <- .prepare(rbind(a[, .fields, drop = FALSE], b[, .fields, drop = FALSE]), s)
  r <- .score(p[[1]], p[[2]], s)
  if (is.null(r)) return(NULL)
  structure(list(points = r$points, evidence = as.data.frame(r$evidence, stringsAsFactors = FALSE)),
            class = "hm_score")
}

#' The evidence of a score as one line
#' @param score An `hm_score` from [hm_score_pair()].
#' @return A single string, e.g. `"+4 same name (Kallias); -6 different father's names (...)"`.
#' @export
hm_reasons <- function(score) .reasons(score$evidence)

#' What a score means
#'
#' *Likely* needs the score and two pieces of evidence that homonymy cannot fake on its
#' own: the same name (not merely a similar one) and the same father's name. Without them
#' a pair is at most *possible*, however high its score.
#'
#' @param score An `hm_score` from [hm_score_pair()].
#' @param s Settings from [hm_settings()].
#' @return `"likely"`, `"possible"` or `"unlikely"`.
#' @export
hm_band <- function(score, s = hm_settings()) .band(score$points, score$evidence$kind, s)

#' @export
print.hm_score <- function(x, ...) {
  cat(sprintf("<hm_score> %+d\n", x$points))
  cat(paste0("  ", sprintf("%+d %s", x$evidence$points, x$evidence$text)), sep = "\n")
  invisible(x)
}
