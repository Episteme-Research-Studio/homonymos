#' Settings of the method
#'
#' @param rules `"classical"` or `"plain"`; see [hm_key()].
#' @param similar Jaro-Winkler similarity at or above which two keys count as similar.
#' @param generation A date gap up to this many years counts neither for nor against.
#' @param lifespan A date gap above this many years rules out one life.
#' @param likely Score at or above which a pair is *likely* one person (if it also has the
#'   same name and the same father's name).
#' @param possible Score at or above which a pair is worth a look.
#' @param block Letters of the name key that two records must share to be compared.
#' @return An object of class `hm_settings`.
#' @examples
#' hm_settings(lifespan = 70)
#' @export
hm_settings <- function(rules = "classical", similar = 0.92, generation = 30, lifespan = 80,
                        likely = 8, possible = 4, block = 3) {
  bad <- function(...) stop(..., call. = FALSE)
  if (!(length(rules) == 1 && rules %in% .rules))
    bad("rules must be one of ", paste(.rules, collapse = ", "), ", not '", rules, "'")
  if (!(similar > 0 && similar <= 1)) bad("similar must be above 0 and at most 1, not ", similar)
  if (generation < 0) bad("generation must be 0 or more years, not ", generation)
  if (lifespan < generation) bad("lifespan (", lifespan, ") must not be shorter than generation (", generation, ")")
  if (possible > likely) bad("possible (", possible, ") must not be above likely (", likely, ")")
  if (block < 1) bad("block must be at least 1 letter, not ", block)
  structure(list(rules = rules, similar = similar, generation = generation, lifespan = lifespan,
                 likely = likely, possible = possible, block = as.integer(block)),
            class = "hm_settings")
}

#' @export
print.hm_settings <- function(x, ...) {
  cat("<hm_settings>", paste(names(x), unlist(x), sep = " = ", collapse = ", "), "\n")
  invisible(x)
}
