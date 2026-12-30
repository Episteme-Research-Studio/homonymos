test_that("settings and scores print readably", {
  expect_output(print(hm_settings()), "<hm_settings> rules = classical")
  sc <- hm_score_pair(rec("a", patronym = "Hermias"), rec("b", patronym = "Hermias"))
  expect_output(print(sc), "<hm_score> \\+8")
  expect_output(print(sc), "\\+4 same father's name \\(Hermias\\)")
})
