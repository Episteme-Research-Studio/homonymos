test_that("Jaro-Winkler matches Winkler's reference values", {
  expect_equal(hm_jaro_winkler("martha", "marhta"), 0.961111)
  expect_equal(hm_jaro_winkler("dwayne", "duane"), 0.84)
  expect_equal(hm_jaro_winkler("dixon", "dicksonx"), 0.813333)
  expect_equal(hm_jaro_winkler("abc", "abc"), 1)
  expect_equal(hm_jaro_winkler("abc", "xyz"), 0)
  expect_equal(hm_jaro_winkler("", "abc"), 0)
})

test_that("Jaro-Winkler is symmetric", {
  expect_equal(hm_jaro_winkler("dionisios", "dionisodoros"), hm_jaro_winkler("dionisodoros", "dionisios"))
})

test_that("very unequal lengths are handled", {
  expect_gt(hm_jaro_winkler("abcdefghij", "a"), 0)
  expect_equal(hm_jaro_winkler("abcdefghij", "j"), 0)
})
