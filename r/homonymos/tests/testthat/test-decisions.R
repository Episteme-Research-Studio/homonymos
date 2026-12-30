test_that("decisions are read and checked", {
  f <- tempfile(fileext = ".csv")
  expect_equal(nrow(hm_read_decisions(f)), 0)                       # a missing file is an empty log
  writeLines(c("a,b,decision", "x,y,same", "x,z,yes"), f)
  expect_error(hm_read_decisions(f), "row 2.*'yes'", class = "homonymos_input_error")
  writeLines(c("left,right", "x,y"), f)
  expect_error(hm_read_decisions(f), "a, b, decision")
  writeLines(c("a,b,decision,note", "x,y,same,two copies"), f)
  d <- hm_read_decisions(f)
  expect_equal(d$note, "two copies")
  expect_equal(names(d), c("a", "b", "decision", "note", "by", "when"))
})
