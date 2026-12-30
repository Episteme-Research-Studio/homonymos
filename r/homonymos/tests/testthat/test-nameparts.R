np <- function(x, rules = "classical") hm_name_parts(x, rules)

test_that("Roman names are read into praenomen, filiation and the name proper", {
  expect_equal(np("C. Iulius C. f. Fab. Caesar"),
               list(praenomen = "C", father = "C", parts = c("Iulius", "Caesar"), freed = FALSE))
  expect_equal(np("Tib. Claudius Nero")$praenomen, "Ti")
  expect_equal(np("M'. Acilius Glabrio")$praenomen, "M'")
  expect_equal(np("Ser. Sulpicius Ser. f. Ser. Galba")$parts, c("Sulpicius", "Galba"))
  expect_equal(np("Q. Baebius Q. f. L. n. Gal. Hispanus")$parts, c("Baebius", "Hispanus"))
  expect_true(np("L. Licinius L. l. Felix")$freed)
  expect_equal(np("L. Licinius L. l. Felix")$father, "")
  expect_equal(np("Gaius Iulius Rufus")$praenomen, "C")
  greek <- paste("\u0393\u03ac\u03b9\u03bf\u03c2", "\u1f38\u03bf\u03cd\u03bb\u03b9\u03bf\u03c2",
                 "\u1fec\u03bf\u1fe6\u03c6\u03bf\u03c2")
  expect_equal(np(greek)$praenomen, "C")
  expect_equal(np("M. Aur. Antoninus")$parts, c("Aurelius", "Antoninus"))
  expect_equal(np("Dionysios")$parts, "Dionysios")
})

test_that("edge cases", {
  expect_equal(np("C.")$parts, "C.")
  expect_equal(np("Titus")$praenomen, "")
  expect_equal(np("Iulius C. Rufus")$praenomen, "")
  expect_equal(np("C. Iulius Rufus", "plain")$parts, c("C.", "Iulius", "Rufus"))
  expect_error(np("C. Iulius", "byzantine"), "rules")
})

test_that("endings apply word by word", {
  expect_equal(hm_key("Iulius Rufus"), "iuliosrufos")
  expect_equal(hm_key("\u1f38\u03bf\u03cd\u03bb\u03b9\u03bf\u03c2 \u1fec\u03bf\u1fe6\u03c6\u03bf\u03c2"), "iuliosrufos")
})
