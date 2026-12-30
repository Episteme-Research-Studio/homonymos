test_that("the method on the gold set", {
  raw <- utils::read.csv(gold_path(), colClasses = "character")
  g <- hm_read(gold_path())
  truth <- gold_truth(g, raw$true_person)
  found <- hm_candidates(g, minimum = -100)
  key <- function(d) apply(d[, c("a", "b")], 1, function(x) paste(sort(x, method = "radix"), collapse = "|"))
  likely <- key(found[found$band == "likely", ])
  expect_setequal(setdiff(likely, truth), c("a14|a17", "a15|a17"))     # the planted namesake trap
  flagged <- key(hm_candidates(g))
  expect_length(setdiff(truth, flagged), 0)                              # every true pair is put to the reviewer
  d <- do.call(rbind, lapply(strsplit(truth, "|", fixed = TRUE),
                             function(p) data.frame(a = p[1], b = p[2], decision = "same")))
  expect_equal(length(unique(hm_resolve(g, d)$persons$person)), length(unique(raw$true_person)))
  trap <- data.frame(a = c("a14", "a14", "a16"), b = c("a16", "a17", "a17"), decision = c("same", "same", "different"))
  expect_equal(paste(hm_resolve(g, trap)$conflicts$a, hm_resolve(g, trap)$conflicts$b), "a16 a17")
})
