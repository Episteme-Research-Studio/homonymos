test_that("only records in one block are compared", {
  expect_equal(nrow(hm_candidates(rbind(rec("a", "Hermias"), rec("b", "Ermias")), minimum = -100)), 0)
})

test_that("candidate rows", {
  c1 <- hm_candidates(rbind(rec("a", patronym = "Hermias"), rec("b", patronym = "Hermias")))
  expect_equal(c1, data.frame(a = "a", b = "b", score = 8L, band = "likely",
                              reasons = "+4 same name (Dionysios); +4 same father's name (Hermias)"),
               ignore_attr = TRUE)
})

test_that("minimum, order, and pair order follow the input", {
  two <- rbind(rec("a"), rec("b"))
  expect_equal(nrow(hm_candidates(two)), 1)
  expect_equal(nrow(hm_candidates(two, minimum = 5)), 0)
  three <- rbind(rec("c"), rec("a", patronym = "H"), rec("b", patronym = "H"))
  got <- hm_candidates(three, minimum = -100)
  expect_equal(paste(got$a, got$b, got$score), c("a b 8", "c a 4", "c b 4"))
  expect_equal(unlist(hm_candidates(rbind(rec("z"), rec("a")))[1, c("a", "b")]), c(a = "z", b = "a"))
})

test_that("empty input gives an empty table with the right columns", {
  got <- hm_candidates(rec("a"))
  expect_equal(names(got), c("a", "b", "score", "band", "reasons"))
  expect_equal(nrow(got), 0)
})
