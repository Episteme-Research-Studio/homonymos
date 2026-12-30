data_path <- system.file("extdata", "attestations.csv", package = "homonymos")

test_that("Greek and Latin spellings meet", {
  pairs <- list(c("Dionysios", "\u0394\u03b9\u03bf\u03bd\u03cd\u03c3\u03b9\u03bf\u03c2"), c("Dionysios", "Dionysius"),
                c("Hermias", "\u1f19\u03c1\u03bc\u03af\u03b1\u03c2"), c("Aristeides", "Aristides"),
                c("Rhodos", "\u1fec\u03cc\u03b4\u03bf\u03c2"), c("Kaunos", "Caunus"))
  for (p in pairs) expect_equal(hm_key(p[1]), hm_key(p[2]))
  expect_false(hm_key("Theodotos") == hm_key("Theodoros"))
})

test_that("Jaro-Winkler reference values", {
  expect_equal(hm_jaro_winkler("martha", "marhta"), 0.961111)
  expect_equal(hm_jaro_winkler("dwayne", "duane"), 0.84)
  expect_equal(hm_jaro_winkler("dixon", "dicksonx"), 0.813333)
})

test_that("conflicts are reported", {
  recs <- hm_read(data_path)
  dec <- data.frame(a = c("a14", "a14", "a16"), b = c("a16", "a17", "a17"),
                    decision = c("same", "same", "different"))
  r <- hm_resolve(recs, dec)
  expect_equal(nrow(r$conflicts), 1)
  expect_equal(r$conflicts$a, "a16")
})
