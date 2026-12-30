kinds <- function(sc) sc$evidence$kind

test_that("names: same, two spellings, transliterated, similar, different", {
  expect_equal(pair_score(rec("a"), rec("b"))$evidence[1, ],
               data.frame(points = 4L, kind = "same name", text = "same name (Dionysios)"), ignore_attr = TRUE)
  expect_equal(kinds(pair_score(rec("a"), rec("b", "Dionysius")))[1], "same name in two spellings")
  expect_equal(kinds(pair_score(rec("a"), rec("b", "\u0394\u03b9\u03bf\u03bd\u03cd\u03c3\u03b9\u03bf\u03c2")))[1],
               "same name")
  expect_equal(pair_score(rec("a", "Theodoros"), rec("b", "Theodotos"))$points, 1L)
  expect_null(pair_score(rec("a"), rec("b", "Dionysodoros")))
  expect_null(pair_score(rec("a", ""), rec("b", "")))
})

test_that("father's names", {
  f <- function(pa, pb) {
    pair_score(rec("a", patronym = pa), rec("b", patronym = pb))$evidence[2, c("points", "kind")]
  }
  same <- f("Hermias", "\u1f19\u03c1\u03bc\u03af\u03b1\u03c2")
  expect_equal(same$points, 4L)
  expect_equal(same$kind, "same father's name")
  expect_equal(f("Theodoros", "Theodotos")$points, 1L)
  expect_equal(f("Hermias", "Kallias")$points, -6L)
  expect_equal(kinds(pair_score(rec("a", patronym = "Hermias"), rec("b"))), "same name")
})

test_that("places", {
  rhodos <- "\u1fec\u03cc\u03b4\u03bf\u03c2"
  expect_true("same place" %in% kinds(pair_score(rec("a", place = "Rhodos"), rec("b", place = rhodos))))
  expect_true("different places" %in% kinds(pair_score(rec("a", place = "Rhodos"), rec("b", place = "Knidos"))))
})

test_that("date gaps and their limits", {
  g <- function(y) {
    e <- pair_score(rec("a", date_from = -200), rec("b", date_from = y))$evidence
    e[startsWith(e$kind, "dates"), c("points", "kind")]
  }
  expect_equal(g(-200)$points, 2L)
  expect_equal(g(-170)$points, 0L)   # 30 years, inclusive
  expect_equal(g(-169)$points, -4L)  # 31
  expect_equal(g(-120)$points, -4L)  # 80, inclusive
  expect_equal(g(-119)$points, -8L)  # 81
  expect_true("dates overlap" %in% kinds(pair_score(rec("a", date_from = -250, date_to = -200),
                                                    rec("b", date_from = -210, date_to = -150))))
  short <- hm_settings(lifespan = 40, generation = 20)
  far <- pair_score(rec("a", date_from = -200), rec("b", date_from = -150), short)
  expect_true("dates too far apart for one life" %in% kinds(far))
})

test_that("role and source", {
  expect_true("same role" %in% kinds(pair_score(rec("a", role = "Prytanis"), rec("b", role = "prytanis"))))
  expect_equal(kinds(pair_score(rec("a", role = "prytanis"), rec("b", role = "priest"))), "same name")
  e <- pair_score(rec("a", source = "IG XII 1, 46"), rec("b", source = "ig xii 1, 46 "))$evidence
  expect_equal(e$points[nrow(e)], -6L)
})

test_that("points, reasons and symmetry", {
  sc <- pair_score(rec("a", patronym = "Hermias"), rec("b", patronym = "Kallias"))
  expect_equal(hm_reasons(sc), "+4 same name (Dionysios); -6 different father's names (Hermias / Kallias)")
  a <- rec("a", "Dionysios", patronym = "Hermias", date_from = -200)
  b <- rec("b", "Dionysius", patronym = "Kallias", date_from = -150)
  expect_equal(pair_score(a, b)$points, pair_score(b, a)$points)
})

test_that("bands: likely needs score, name and father", {
  full <- pair_score(rec("a", patronym = "Hermias", place = "Rhodos", date_from = -200),
                     rec("b", patronym = "Hermias", place = "Rhodos", date_from = -200))
  expect_equal(hm_band(full), "likely")
  nofather <- pair_score(rec("a", place = "Rhodos", date_from = -200, role = "priest"),
                         rec("b", place = "Rhodos", date_from = -200, role = "priest"))
  expect_gte(nofather$points, 8)
  expect_equal(hm_band(nofather), "possible")
  similar <- pair_score(rec("a", "Theodoros", patronym = "Kallias", place = "Rhodos", date_from = -200, role = "p"),
                        rec("b", "Theodotos", patronym = "Kallias", place = "Rhodos", date_from = -200, role = "p"))
  expect_equal(hm_band(similar), "possible")
  expect_equal(hm_band(pair_score(rec("a"), rec("b"))), "possible")
})
