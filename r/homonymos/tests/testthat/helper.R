gold_path <- function() system.file("extdata", "attestations.csv", package = "homonymos")

rec <- function(id = "x", name = "Dionysios", ...) {
  hm_records(data.frame(id = id, name = name, ..., stringsAsFactors = FALSE))
}

pair_score <- function(a, b, s = hm_settings()) hm_score_pair(a, b, s)

gold_truth <- function(recs, truth) {
  by <- split(recs$id, truth)
  pairs <- unlist(lapply(by, function(ids) {
    if (length(ids) < 2) return(character())
    apply(utils::combn(sort(ids, method = "radix"), 2), 2, paste, collapse = "|")
  }), use.names = FALSE)
  sort(pairs, method = "radix")
}

make_recs <- function(...) do.call(rbind, lapply(c(...), function(i) rec(i)))

ev <- function(a, b) {
  sc <- hm_score_pair(rec("a", a), rec("b", b))
  stats::setNames(sc$evidence$points, sc$evidence$kind)
}
