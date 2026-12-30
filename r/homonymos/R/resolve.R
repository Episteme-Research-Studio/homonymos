#' Build persons from decisions
#'
#' Persons are built from `same` decisions alone: if a is b and b is c, then a is c. A
#' `different` decision does not split anything; if a chain of `same` decisions joins two
#' records that someone marked `different`, the pair is reported as a conflict. Scores
#' never make persons; only decisions do.
#'
#' @param recs Records from [hm_read()], in the order persons are to be numbered.
#' @param decisions A data frame with columns `a`, `b` and `decision`, e.g. from
#'   [hm_read_decisions()]. The last decision on a pair counts.
#' @return A list with `persons` (each record's `id` and `person`, numbered `P00001` ... by
#'   first appearance), `conflicts` (`a`, `b`, `person`, `note`) and `ignored` (decisions
#'   naming an id not in `recs`).
#' @examples
#' recs <- hm_read(system.file("extdata", "attestations.csv", package = "homonymos"))
#' d <- data.frame(a = c("a01", "a02"), b = c("a02", "a03"), decision = "same")
#' head(hm_resolve(recs, d)$persons)
#' @export
hm_resolve <- function(recs, decisions) {
  decisions <- .check_decisions(decisions)
  ids <- recs$id
  parent <- stats::setNames(ids, ids)
  find <- function(x) {
    while (parent[[x]] != x) x <- parent[[x]]
    x
  }
  known <- decisions$a %in% ids & decisions$b %in% ids
  last <- list()
  for (k in which(known)) {
    pr <- sort(c(decisions$a[k], decisions$b[k]), method = "radix")
    last[[paste(pr, collapse = "\r")]] <- list(a = pr[1], b = pr[2], decision = decisions$decision[k])
  }
  for (d in last) {
    if (d$decision != "same") next
    ra <- find(d$a)
    rb <- find(d$b)
    if (ra != rb) {
      pair <- sort(c(ra, rb), method = "radix")
      parent[[pair[2]]] <- pair[1]
    }
  }
  root <- vapply(ids, find, "", USE.NAMES = FALSE)
  first <- unique(root)                       # roots in order of first appearance
  pid <- stats::setNames(sprintf("P%05d", seq_along(first)), first)
  clash <- Filter(function(d) d$decision == "different" && find(d$a) == find(d$b), last)
  conflicts <- data.frame(a = vapply(clash, `[[`, "", "a"), b = vapply(clash, `[[`, "", "b"),
                          person = vapply(clash, function(d) pid[[find(d$a)]], ""),
                          note = rep("marked different, but joined through other 'same' decisions", length(clash)),
                          stringsAsFactors = FALSE)
  rownames(conflicts) <- NULL
  ignored <- decisions[!known, , drop = FALSE]
  rownames(ignored) <- NULL
  list(persons = data.frame(id = ids, person = unname(pid[root]), stringsAsFactors = FALSE),
       conflicts = conflicts, ignored = ignored)
}
