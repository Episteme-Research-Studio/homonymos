.rules <- c("classical", "plain")

# Greek letters and their transliteration; two-letter groups first.
.greek_from <- c("\u03b3\u03b3", "\u03b3\u03ba", "\u03b3\u03be", "\u03b3\u03c7", "\u03bf\u03c5",
                 "\u03b1", "\u03b2", "\u03b3", "\u03b4", "\u03b5", "\u03b6", "\u03b7", "\u03b8",
                 "\u03b9", "\u03ba", "\u03bb", "\u03bc", "\u03bd", "\u03be", "\u03bf", "\u03c0",
                 "\u03c1", "\u03c3", "\u03c2", "\u03c4", "\u03c5", "\u03c6", "\u03c7", "\u03c8",
                 "\u03c9")
.greek_to <- c("ng", "nk", "nx", "nch", "ou", "a", "b", "g", "d", "e", "z", "e", "th", "i", "k",
               "l", "m", "n", "x", "o", "p", "r", "s", "s", "t", "y", "ph", "ch", "ps", "o")
# Latin endings brought to their Greek forms, longest first; only the first that fits applies.
.endings <- c(ius = "ios", us = "os", um = "on")
# Letter groups merged under the classical rules, in this order.
.merges <- c(ph = "f", th = "t", ch = "k", rh = "r", c = "k", y = "i", ae = "ai", oe = "oi",
             ou = "u", ei = "i", j = "i")
.min_stem <- 3L

.rough <- function(word) {
  d <- stri_trans_nfd(word)
  head <- substr(d, 1, 4)
  if (!grepl("\u0314", head, fixed = TRUE)) return(d)
  first <- stri_trans_tolower(substr(stri_replace_all_regex(head, "\\p{Mn}", ""), 1, 1))
  if (first == "\u03c1") paste0("rh", substr(d, 2, nchar(d))) else paste0("h", d)
}

.plain1 <- function(t) {
  if (is.na(t) || !nzchar(t)) return("")
  words <- strsplit(trimws(t), "\\s+")[[1]]
  s <- paste(vapply(words, .rough, ""), collapse = " ")
  s <- stri_trans_tolower(stri_replace_all_regex(stri_trans_nfkd(s), "\\p{Mn}", ""))
  s <- stri_replace_all_fixed(s, .greek_from, .greek_to, vectorize_all = FALSE)
  gsub("[^a-z]", "", s)
}

.word1 <- function(s, rules) {
  if (rules == "classical") {
    for (e in names(.endings)) {
      if (endsWith(s, e) && nchar(s) >= nchar(e) + .min_stem) {
        s <- paste0(substr(s, 1, nchar(s) - nchar(e)), .endings[[e]])
        break
      }
    }
    s <- stri_replace_all_fixed(s, names(.merges), unname(.merges), vectorize_all = FALSE)
  }
  s
}

.key1 <- function(text, rules) {
  if (is.na(text)) return("")
  words <- strsplit(trimws(text), "\\s+")[[1]]
  s <- paste(vapply(words, function(w) .word1(.plain1(w), rules), ""), collapse = "")
  ch <- strsplit(s, "")[[1]]
  if (!length(ch)) return("")
  paste(ch[c(TRUE, ch[-1] != ch[-length(ch)])], collapse = "")
}

#' A name in plain Latin letters
#'
#' Lower case, accents removed, a Greek rough breathing written as `h`, Greek
#' transliterated, and only the letters a-z kept.
#'
#' @param text A character vector of names as written, in Greek or Latin script.
#' @return A character vector of the same length; `NA` and empty names give `""`.
#' @examples
#' hm_plain(c("\u1f19\u03c1\u03bc\u03af\u03b1\u03c2", "[Apoll]onios"))
#' @export
hm_plain <- function(text) {
  vapply(as.character(text), .plain1, "", USE.NAMES = FALSE)
}

#' The comparison key of a name
#'
#' Under the `"classical"` rules, word by word, Latin endings are brought to their Greek forms
#' (*-ius* to *-ios*, *-us* to *-os*, *-um* to *-on*) and letter groups that Greek and
#' Latin spell differently are merged (*ph/f*, *c/k*, *ae/ai*, *ei/i* and others). Under
#' both rules doubled letters are collapsed. Two names with the same key count as the
#' same name.
#'
#' @param text A character vector of names.
#' @param rules `"classical"` (join Greek and Latin spellings) or `"plain"` (only fold
#'   case, accents, Greek letters and doubled letters).
#' @return A character vector of keys.
#' @examples
#' hm_key(c("Dionysios", "Dionysius", "\u0394\u03b9\u03bf\u03bd\u03cd\u03c3\u03b9\u03bf\u03c2"))
#' @export
hm_key <- function(text, rules = "classical") {
  if (!(length(rules) == 1 && rules %in% .rules))
    stop("rules must be one of ", paste(.rules, collapse = ", "), call. = FALSE)
  vapply(as.character(text), .key1, "", rules = rules, USE.NAMES = FALSE)
}
