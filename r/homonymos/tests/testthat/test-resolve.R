dec <- function(...) {
  if (!length(c(...))) return(data.frame(a = character(), b = character(), decision = character()))
  m <- matrix(c(...), ncol = 3, byrow = TRUE)
  data.frame(a = m[, 1], b = m[, 2], decision = m[, 3], stringsAsFactors = FALSE)
}

test_that("no decisions: one person each", {
  r <- hm_resolve(make_recs("a", "b"), dec())
  expect_equal(r$persons$person, c("P00001", "P00002"))
  expect_equal(nrow(r$conflicts), 0)
})

test_that("chains, last decision, conflicts", {
  expect_equal(unique(hm_resolve(make_recs("a", "b", "c"), dec("a", "b", "same", "b", "c", "same"))$persons$person),
               "P00001")
  changed <- hm_resolve(make_recs("a", "b"), dec("a", "b", "same", "b", "a", "unsure"))
  expect_length(unique(changed$persons$person), 2)
  r <- hm_resolve(make_recs("a", "b", "c"), dec("a", "b", "same", "b", "c", "same", "a", "c", "different"))
  expect_equal(unlist(r$conflicts[1, c("a", "b", "person")]), c(a = "a", b = "c", person = "P00001"))
})

test_that("persons are numbered by first appearance", {
  r <- hm_resolve(make_recs("c", "a", "b"), dec("a", "b", "same"))
  expect_equal(r$persons$person, c("P00001", "P00002", "P00002"))
  r <- hm_resolve(make_recs("b", "c", "a"), dec("a", "b", "same"))
  expect_equal(r$persons$person, c("P00001", "P00002", "P00001"))
})

test_that("decisions on unknown ids are ignored and listed", {
  r <- hm_resolve(make_recs("a"), dec("a", "zz", "same"))
  expect_equal(r$ignored$b, "zz")
})

test_that("bad decisions are refused", {
  expect_error(hm_resolve(make_recs("a", "b"), dec("a", "b", "maybe")), "'maybe'")
})
