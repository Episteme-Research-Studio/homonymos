#' Homonymos: are these attestations the same person?
#'
#' Transparent record linkage for prosopography, archives and genealogy. Pairs of
#' attestations are proposed with a stated reason for every point of every score; a
#' person decides; the decisions are logged; and persons are built from the decisions
#' alone, with contradictions reported. Greek and Latin spellings of one name are
#' brought together.
#'
#' The functions follow the method in order: [hm_key()] and [hm_jaro_winkler()]
#' compare names, [hm_read()] reads attestations, [hm_score_pair()] and [hm_band()]
#' score a pair, [hm_candidates()] proposes pairs, [hm_read_decisions()] reads the
#' reviewer's log and [hm_resolve()] builds persons.
#'
#' This package is a port of the Python package of the same name, rule for rule; the
#' two are tested against each other on the same data and give the same results.
#'
#' @keywords internal
#' @importFrom stringi stri_trans_nfd stri_trans_nfkd stri_replace_all_regex stri_trans_tolower
#'   stri_replace_all_fixed stri_enc_isutf8
#' @importFrom utils read.csv combn
"_PACKAGE"

.input_error <- function(msg) {
  stop(structure(class = c("homonymos_input_error", "error", "condition"),
                 list(message = msg, call = NULL)))
}
