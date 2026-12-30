test_that("defaults", {
  s <- hm_settings()
  expect_s3_class(s, "hm_settings")
  expect_equal(unclass(s)[c("rules", "similar", "generation", "lifespan", "likely", "possible", "block")],
               list(rules = "classical", similar = 0.92, generation = 30, lifespan = 80,
                    likely = 8, possible = 4, block = 3))
})

test_that("invalid settings are refused", {
  expect_error(hm_settings(rules = "byzantine"), "rules")
  expect_error(hm_settings(similar = 1.5), "similar")
  expect_error(hm_settings(similar = 0), "similar")
  expect_error(hm_settings(generation = -1), "generation")
  expect_error(hm_settings(generation = 90, lifespan = 80), "lifespan")
  expect_error(hm_settings(possible = 9, likely = 8), "possible")
  expect_error(hm_settings(block = 0), "block")
})
