.part_blocks <- function(prepared) {
  parts <- lapply(prepared, `[[`, ".parts")
  idx <- rep(seq_along(parts), lengths(parts))
  groups <- split(idx, unlist(parts, use.names = FALSE))
  multi <- unique(unlist(parts[lengths(parts) >= 2], use.names = FALSE))
  groups <- groups[names(groups) %in% multi]
  groups[lengths(groups) > 1]
}

#' Propose the pairs worth deciding
#'
#' Records are compared within a block (the first letters of the key of the name proper)
#' and, under the classical rules, when their names share a part, so that *Pacatianus*
#' meets *Claudius Sollemnius Pacatianus*. Each pair is compared once.
#'
#' @param recs Records from [hm_read()] or [hm_records()].
#' @param s Settings from [hm_settings()].
#' @param minimum Lowest score to keep; by default the *possible* threshold.
#' @return A data frame with columns `a`, `b`, `score`, `band` and `reasons`, highest score
#'   first, then by ids. Within a pair, `a` is the record that comes first in `recs`.
#' @examples
#' recs <- hm_read(system.file("extdata", "attestations.csv", package = "homonymos"))
#' head(hm_candidates(recs))
#' @export
hm_candidates <- function(recs, s = hm_settings(), minimum = NULL) {
  if (is.null(minimum)) minimum <- s$possible
  prepared <- .prepare(recs, s)
  keys <- vapply(prepared, `[[`, "", ".k")
  has <- nzchar(keys)
  blocks <- split(seq_len(nrow(recs))[has], substr(keys[has], 1, s$block))
  if (s$rules == "classical") blocks <- c(blocks, .part_blocks(prepared))
  seen <- new.env(hash = TRUE, parent = emptyenv())
  out <- list()
  for (g in blocks) {
    if (length(g) < 2) next
    for (i in seq_len(length(g) - 1)) for (j in (i + 1):length(g)) {
      ck <- paste(g[i], g[j])
      if (!is.null(seen[[ck]])) next
      assign(ck, TRUE, envir = seen)
      a <- prepared[[g[i]]]
      b <- prepared[[g[j]]]
      r <- .score(a, b, s)
      if (is.null(r) || r$points < minimum) next
      out[[length(out) + 1L]] <- list(a = a$id, b = b$id, score = r$points,
                                      band = .band(r$points, r$evidence$kind, s), reasons = .reasons(r$evidence))
    }
  }
  df <- data.frame(a = vapply(out, `[[`, "", "a"), b = vapply(out, `[[`, "", "b"),
                   score = vapply(out, `[[`, 0L, "score"), band = vapply(out, `[[`, "", "band"),
                   reasons = vapply(out, `[[`, "", "reasons"), stringsAsFactors = FALSE)
  df <- df[order(-df$score, df$a, df$b, method = "radix"), , drop = FALSE]
  rownames(df) <- NULL
  df
}
