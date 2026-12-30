ev <- function(a, b) {
  sc <- hm_score_pair(rec("a", a), rec("b", b))
  stats::setNames(sc$evidence$points, sc$evidence$kind)
}

test_that("praenomen and tribe do not hide the same name", {
  expect_equal(ev("C. Iulius C. f. Fab. Rufus", "C. Iulius Rufus")[["same name"]], 4L)
})

test_that("parts of names", {
  e <- ev("Q. Baebius Hispanus", "Q. Baebius Hispanus Pompeius Marcellus Antonius Silo")
  expect_equal(e[["one name within the other"]], 3L)
  expect_equal(e[["same praenomen"]], 1L)
  expect_false("similar names" %in% names(ev("Caecilius Celer", "Caecilius Celer Rectus")))
  expect_equal(ev("Pacatianus", "Claudius Sollemnius Pacatianus"), c("one name part shared" = 1L))
  expect_null(hm_score_pair(rec("a", "Asinius Rufus"), rec("b", "Pomponius Rufus")))
})

test_that("praenomen, filiation and status", {
  expect_equal(ev("L. Annius Rufus", "M. Annius Rufus")[["different praenomina"]], -4L)
  expect_equal(ev("T. Flavius T. f. Celer", "T. Flavius T. f. Celer")[["same filiation"]], 1L)
  expect_equal(ev("T. Flavius T. f. Celer", "T. Flavius M. f. Celer")[["different filiation"]], -6L)
  expect_equal(ev("C. Iulius C. f. Rufus", "C. Iulius C. l. Rufus")[["one freeborn, one freed"]], -6L)
  sc <- hm_score_pair(rec("a", "T. Flavius T. f. Celer", patronym = "Titus"),
                      rec("b", "T. Flavius M. f. Celer", patronym = "Titus"))
  expect_false("different filiation" %in% sc$evidence$kind)
})

test_that("part evidence is never likely", {
  sc <- hm_score_pair(rec("a", "Q. Baebius Hispanus", patronym = "Quintus", place = "Roma", date_from = 120, role = "cos"),
                      rec("b", "Q. Baebius Hispanus Marcellus", patronym = "Quintus", place = "Roma", date_from = 120, role = "cos"))
  expect_gte(sc$points, 8)
  expect_equal(hm_band(sc), "possible")
})

test_that("pairs meet through a shared part, once", {
  got <- hm_candidates(rbind(rec("a", "Q. Baebius Hispanus", role = "s"), rec("b", "Calvisius Baebius Hispanus Silo", role = "s")))
  expect_equal(nrow(got), 1)
  expect_equal(nrow(hm_candidates(rbind(rec("a", "C. Iulius Rufus Celer"), rec("b", "C. Iulius Rufus Celer")), minimum = -100)), 1)
})

test_that("the Roman test set", {
  path <- system.file("extdata", "roman.csv", package = "homonymos")
  raw <- utils::read.csv(path, colClasses = "character", encoding = "UTF-8")
  g <- hm_read(path)
  truth <- gold_truth(g, raw$true_person)
  found <- hm_candidates(g)
  key <- apply(found[, c("a", "b")], 1, function(x) paste(sort(x, method = "radix"), collapse = "|"))
  expect_length(setdiff(truth, key), 0)
  expect_false(any(found$band == "likely"))
})
