test_that("years are read as integers, blank as unknown, text as an error", {
  r <- hm_records(data.frame(name = c("A", "B", "C"), date_from = c("-238", "-238.0", ""),
                             stringsAsFactors = FALSE))
  expect_equal(r$date_from, c(-238L, -238L, NA))
  expect_error(hm_records(data.frame(name = c("A", "B"), date_from = c("1", "c. 200 BC"))),
               "row 2.*date_from.*c\\. 200 BC", class = "homonymos_input_error")
})

test_that("one year fills the other; reversed years are refused", {
  r <- hm_records(data.frame(name = c("A", "B"), date_from = c("-200", ""), date_to = c("", "-100")))
  expect_equal(r$date_to[1], -200L)
  expect_equal(r$date_from[2], -100L)
  expect_error(hm_records(data.frame(name = "A", date_from = "-100", date_to = "-200")), "after")
})

test_that("columns are mapped, the rest kept, ids numbered", {
  df <- data.frame(ident = "1", nomen = "Kallias", father = "Hipponikos", note = "x")
  r <- hm_records(df, list(id = "ident", name = "nomen", patronym = "father"))
  expect_equal(c(r$id, r$name, r$patronym, r$note), c("1", "Kallias", "Hipponikos", "x"))
  expect_equal(hm_records(data.frame(name = c("A", "B")))$id, c("r1", "r2"))
})

test_that("bad input is refused with a clear message", {
  expect_error(hm_records(data.frame(id = c("a", "a"), name = c("A", "B"))), "duplicate id 'a'.*row 2")
  expect_error(hm_records(data.frame(name = "A"), list(father = "f")), "unknown field 'father'")
  expect_error(hm_records(data.frame(nomen = "A")), "no column 'name'")
})

test_that("files: UTF-8 with a byte-order mark, missing, empty, not UTF-8", {
  f <- tempfile(fileext = ".csv")
  writeBin(c(as.raw(c(0xef, 0xbb, 0xbf)), charToRaw(enc2utf8("id,name\n1,\u1f19\u03c1\u03bc\u03af\u03b1\u03c2\n"))), f)
  expect_equal(hm_read(f)$name, "\u1f19\u03c1\u03bc\u03af\u03b1\u03c2")
  expect_error(hm_read(tempfile()), "not found", class = "homonymos_input_error")
  writeLines(character(), f)
  expect_error(hm_read(f), "empty")
  writeBin(as.raw(c(charToRaw("id,name\n1,Nov"), 0xe1, charToRaw("k\n"))), f)
  expect_error(hm_read(f), "UTF-8")
})

test_that("the gold set reads", {
  r <- hm_read(gold_path())
  expect_equal(nrow(r), 32)
  expect_equal(r$id[1], "a01")
})
