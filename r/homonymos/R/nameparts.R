# The tables are those of the Python module homonymos.nameparts, in the same order.
.praenomina <- c(A = "A", Ap = "Ap", App = "Ap", C = "C", G = "C", Cn = "Cn", Gn = "Cn", D = "D", K = "K",
                 L = "L", M = "M", "M'" = "M'", Mam = "Mam", N = "N", Num = "N", P = "P", Q = "Q", Ser = "Ser",
                 Sex = "Sex", S = "Sex", Sp = "Sp", T = "T", Ti = "Ti", Tib = "Ti", V = "V", Vib = "V")
.praenomina_written <- list(
  A = c("Aulus", "\u0391\u1f56\u03bb\u03bf\u03c2"), Ap = c("Appius", "\u1f0c\u03c0\u03c0\u03b9\u03bf\u03c2"),
  C = c("Gaius", "Caius", "\u0393\u03ac\u03b9\u03bf\u03c2"),
  Cn = c("Gnaeus", "Cnaeus", "\u0393\u03bd\u03b1\u1fd6\u03bf\u03c2"),
  D = c("Decimus", "\u0394\u03ad\u03ba\u03bc\u03bf\u03c2", "\u0394\u03ad\u03ba\u03b9\u03bc\u03bf\u03c2"),
  L = c("Lucius", "\u039b\u03b5\u03cd\u03ba\u03b9\u03bf\u03c2"),
  M = c("Marcus", "\u039c\u1fb6\u03c1\u03ba\u03bf\u03c2", "\u039c\u03ac\u03c1\u03ba\u03bf\u03c2"),
  "M'" = c("Manius", "\u039c\u03ac\u03bd\u03b9\u03bf\u03c2"), N = c("Numerius", "\u039d\u03bf\u03c5\u03bc\u03ad\u03c1\u03b9\u03bf\u03c2"),
  P = c("Publius", "\u03a0\u03cc\u03c0\u03bb\u03b9\u03bf\u03c2", "\u03a0\u03bf\u03cd\u03c0\u03bb\u03b9\u03bf\u03c2"),
  Q = c("Quintus", "\u039a\u03cc\u03b9\u03bd\u03c4\u03bf\u03c2", "\u039a\u03bf\u0390\u03bd\u03c4\u03bf\u03c2"),
  Ser = c("Servius", "\u03a3\u03b5\u03c1\u03bf\u03cd\u03b9\u03bf\u03c2", "\u03a3\u03ad\u03c1\u03bf\u03c5\u03b9\u03bf\u03c2"),
  Sex = c("Sextus", "\u03a3\u03ad\u03be\u03c4\u03bf\u03c2"), Sp = c("Spurius", "\u03a3\u03c0\u03cc\u03c1\u03b9\u03bf\u03c2"),
  T = c("Titus", "\u03a4\u03af\u03c4\u03bf\u03c2"), Ti = c("Tiberius", "\u03a4\u03b9\u03b2\u03ad\u03c1\u03b9\u03bf\u03c2"))
.tribes <- c("Aem", "Ani", "Arn", "Cam", "Cla", "Clu", "Col", "Cor", "Esq", "Fab", "Fal", "Gal", "Hor",
             "Lem", "Mae", "Men", "Ouf", "Pal", "Pap", "Pol", "Pom", "Pub", "Pup", "Qui", "Quir", "Rom",
             "Sab", "Sca", "Ser", "Ste", "Stel", "Sub", "Suc", "Ter", "Tro", "Vel", "Vol", "Vot", "Volt")
.nomen_abbr <- c(Ael = "Aelius", Ant = "Antonius", Anton = "Antonius", Aur = "Aurelius", Aurel = "Aurelius",
                 Cl = "Claudius", Claud = "Claudius", Corn = "Cornelius", Cornel = "Cornelius", Fl = "Flavius",
                 Flav = "Flavius", Iul = "Iulius", Iu = "Iulius", Jul = "Iulius", Pomp = "Pompeius",
                 Sept = "Septimius", Ulp = "Ulpius", Val = "Valerius")
.relations <- c("f", "n", "l")

.written_index <- new.env(parent = emptyenv())
.written <- function() {
  if (is.null(.written_index$map)) {
    words <- unlist(.praenomina_written, use.names = FALSE)
    abbr <- rep(names(.praenomina_written), lengths(.praenomina_written))
    .written_index$map <- stats::setNames(abbr, hm_key(words))
  }
  .written_index$map
}

.abbr <- function(w) if (endsWith(w, ".") && nchar(w) > 1) substr(w, 1, nchar(w) - 1) else NA_character_

.parse1 <- function(text, rules) {
  words <- strsplit(trimws(if (is.na(text)) "" else text), "\\s+")[[1]]
  words <- words[nzchar(words)]
  if (rules == "plain" || length(words) < 2) return(list(praenomen = "", father = "", parts = words, freed = FALSE))
  praenomen <- ""
  first <- .abbr(words[1])
  written <- .written()
  if (!is.na(first) && first %in% names(.praenomina)) {
    praenomen <- .praenomina[[first]]
    words <- words[-1]
  } else if (hm_key(words[1]) %in% names(written)) {
    praenomen <- written[[hm_key(words[1])]]
    words <- words[-1]
  }
  father <- ""
  freed <- FALSE
  parts <- character()
  i <- 1
  while (i <= length(words)) {
    a <- .abbr(words[i])
    nxt <- if (i < length(words)) .abbr(words[i + 1]) else NA_character_
    if (!is.na(a) && a %in% names(.praenomina) && !is.na(nxt) && nxt %in% .relations) {
      if (nxt == "f" && !nzchar(father)) father <- .praenomina[[a]]
      freed <- freed || nxt == "l"
      i <- i + 2
    } else if (!is.na(a) && a %in% .tribes && i > 1) {
      i <- i + 1
    } else if (!is.na(a) && a %in% names(.nomen_abbr)) {
      parts <- c(parts, .nomen_abbr[[a]])
      i <- i + 1
    } else {
      parts <- c(parts, words[i])
      i <- i + 1
    }
  }
  list(praenomen = praenomen, father = father, parts = parts, freed = freed)
}

#' The parts of a name
#'
#' Under the `"classical"` rules a Roman name is read as an epigrapher reads it: a
#' praenomen at the start (abbreviated, *C.*, *Ti.*, *M'.*, or written out, *Gaius*,
#' *\u0393\u03ac\u03b9\u03bf\u03c2*), a filiation (*C. f.*, *L. n.*) whose first praenomen is the father's,
#' a freedman's mark (*L. l.*), and a tribe (*Fab.*, *Quir.*), leaving the name proper,
#' with common nomen abbreviations (*Aur.*, *Fl.*, *Cl.*) written out. A Greek name comes
#' through whole. Under the `"plain"` rules the parts are the words.
#'
#' @param text A single name as written.
#' @param rules `"classical"` or `"plain"`.
#' @return A list with `praenomen` (canonical abbreviation or `""`), `father` (the father's
#'   praenomen or `""`), `parts` (the name proper, word by word) and `freed` (logical).
#' @examples
#' hm_name_parts("C. Iulius C. f. Fab. Caesar")
#' @export
hm_name_parts <- function(text, rules = "classical") {
  if (!(length(rules) == 1 && rules %in% .rules))
    stop("rules must be one of ", paste(.rules, collapse = ", "), call. = FALSE)
  .parse1(text, rules)
}
