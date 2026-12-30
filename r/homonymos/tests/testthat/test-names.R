test_that("plain() lower-cases, strips accents and transliterates Greek", {
  expect_equal(hm_plain(c("Dionysios", "\u0394\u03b9\u03bf\u03bd\u03cd\u03c3\u03b9\u03bf\u03c2")),
               c("dionysios", "dionysios"))
  expect_equal(hm_plain("\u1f19\u03c1\u03bc\u03af\u03b1\u03c2"), "hermias")       # rough breathing as h
  expect_equal(hm_plain("\u1fec\u03cc\u03b4\u03bf\u03c2"), "rhodos")             # initial rho
  expect_equal(hm_plain("\u1f04\u03b3\u03b3\u03b5\u03bb\u03bf\u03c2"), "angelos")
  expect_equal(hm_plain("[\u1f08\u03c0\u03bf\u03bb\u03bb]\u03ce\u03bd\u03b9\u03bf\u03c2"), "apollonios")
  expect_equal(hm_plain("Nov\u00e1kov\u00e1"), "novakova")
  expect_equal(hm_plain(c("", NA)), c("", ""))
  expect_equal(hm_plain("Aur. Diogenes-2 (?)"), "aurdiogenes")
})

test_that("spellings of one name share a key", {
  pairs <- list(c("Dionysios", "Dionysius"), c("Apollonios", "Apollonius"), c("Philippos", "Philippus"),
                c("Kallikrates", "Kallicrates"), c("Kaunos", "Caunus"), c("Aristeides", "Aristides"),
                c("Iason", "Jason"), c("Phoibos", "Phoebus"),
                c("Hermias", "\u1f19\u03c1\u03bc\u03af\u03b1\u03c2"), c("Rhodos", "\u1fec\u03cc\u03b4\u03bf\u03c2"))
  for (p in pairs) expect_equal(hm_key(p[1]), hm_key(p[2]), label = p[1])
})

test_that("different names keep different keys", {
  expect_false(hm_key("Dionysios") == hm_key("Dionysodoros"))
  expect_false(hm_key("Theodotos") == hm_key("Theodoros"))
  expect_false(hm_key("Apollonios") == hm_key("Apollodoros"))
})

test_that("plain rules fold accents but not endings; short names keep their ending", {
  expect_equal(hm_key("Nov\u00e1kov\u00e1", "plain"), hm_key("Novakova", "plain"))
  expect_false(hm_key("Novak", "plain") == hm_key("Novakus", "plain"))
  expect_equal(hm_key(c("Pius", "Marius")), c("pius", "marios"))
  expect_equal(hm_key("Kallias", "plain"), "kalias")
})

test_that("unknown rules are refused", {
  expect_error(hm_key("Dionysios", "byzantine"), "rules")
})
