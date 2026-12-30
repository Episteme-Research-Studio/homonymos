# Homonymos for R: are these attestations the same person?
# A port of the Python package, rule for rule; the two are tested against each
# other on the same data. See the Python core.py for the method in prose.

.greek_from <- c("\u03b3\u03b3", "\u03b3\u03ba", "\u03b3\u03be", "\u03b3\u03c7", "\u03bf\u03c5", "\u03b1", "\u03b2", "\u03b3", "\u03b4", "\u03b5", "\u03b6", "\u03b7", "\u03b8", "\u03b9", "\u03ba", "\u03bb", "\u03bc", "\u03bd", "\u03be", "\u03bf", "\u03c0", "\u03c1", "\u03c3", "\u03c2", "\u03c4", "\u03c5", "\u03c6", "\u03c7", "\u03c8", "\u03c9")
.greek_to <- c("ng", "nk", "nx", "nch", "ou", "a", "b", "g", "d", "e", "z", "e", "th", "i", "k", "l", "m", "n", "x", "o", "p", "r", "s", "s", "t", "y", "ph", "ch", "ps", "o")
.endings <- c(ius = "ios", us = "os", um = "on")
.merges <- c(ph = "f", th = "t", ch = "k", rh = "r", c = "k", y = "i", ae = "ai", oe = "oi",
             ou = "u", ei = "i", j = "i")

.rough <- function(word) {
  d <- stri_trans_nfd(word)
  head <- substr(d, 1, 4)
  if (!grepl("\u0314", head, fixed = TRUE)) return(d)
  base <- stri_trans_tolower(substr(stri_replace_all_regex(head, "\\p{Mn}", ""), 1, 1))
  if (base == "\u03c1") paste0("rh", substr(d, 2, nchar(d))) else paste0("h", d)
}

#' Lower case, accents removed, Greek transliterated (rough breathing as h), a-z only.
hm_plain <- function(text) {
  vapply(text, function(t) {
    if (is.na(t) || !nzchar(t)) return("")
    words <- strsplit(trimws(t), "\\s+")[[1]]
    s <- paste(vapply(words, .rough, ""), collapse = " ")
    s <- stri_trans_tolower(stri_replace_all_regex(stri_trans_nfkd(s), "\\p{Mn}", ""))
    for (k in seq_along(.greek_from)) s <- stri_replace_all_fixed(s, .greek_from[k], .greek_to[k])
    gsub("[^a-z]", "", s)
  }, "", USE.NAMES = FALSE)
}

#' The comparison key of a name ("classical" joins Greek and Latin spellings).
hm_key <- function(text, rules = "classical") {
  vapply(hm_plain(text), function(s) {
    if (rules == "classical") {
      for (e in names(.endings)) {
        if (endsWith(s, e) && nchar(s) > nchar(e) + 2) {
          s <- paste0(substr(s, 1, nchar(s) - nchar(e)), .endings[[e]]); break
        }
      }
      for (m in names(.merges)) s <- stri_replace_all_fixed(s, m, .merges[[m]])
    }
    ch <- strsplit(s, "")[[1]]
    if (!length(ch)) return("")
    keep <- c(TRUE, ch[-1] != ch[-length(ch)])
    paste(ch[keep], collapse = "")
  }, "", USE.NAMES = FALSE)
}

#' Jaro-Winkler similarity (prefix scale 0.1, prefix up to 4), rounded to 6 places.
.jw_cache <- new.env(hash = TRUE)
hm_jaro_winkler <- function(a, b) {
  if (identical(a, b)) return(1)
  ck <- paste(a, b, sep = "\r")
  hit <- .jw_cache[[ck]]
  if (!is.null(hit)) return(hit)
  v <- .jw(a, b); assign(ck, v, envir = .jw_cache); v
}
.jw <- function(a, b) {
  x <- strsplit(a, "")[[1]]; y <- strsplit(b, "")[[1]]
  la <- length(x); lb <- length(y)
  if (!la || !lb) return(0)
  window <- max(max(la, lb) %/% 2 - 1, 0)
  ma <- logical(la); mb <- logical(lb); m <- 0
  for (i in seq_len(la)) {
    lo <- max(1, i - window); hi <- min(i + window, lb)
    if (lo > hi) next
    for (j in lo:hi) if (!mb[j] && x[i] == y[j]) { ma[i] <- TRUE; mb[j] <- TRUE; m <- m + 1; break }
  }
  if (!m) return(0)
  t <- sum(x[ma] != y[mb]) / 2
  jaro <- (m / la + m / lb + (m - t) / m) / 3
  p <- 0
  for (k in seq_len(min(4, la, lb))) { if (x[k] != y[k]) break; p <- p + 1 }
  round(jaro + p * 0.1 * (1 - jaro), 6)
}

#' Settings, as in the Python package.
hm_settings <- function(rules = "classical", similar = 0.92, generation = 30, lifespan = 80,
                        likely = 8, possible = 4, block = 3) {
  list(rules = rules, similar = similar, generation = generation, lifespan = lifespan,
       likely = likely, possible = possible, block = block)
}

.year <- function(v) suppressWarnings(as.integer(floor(as.numeric(v))))

#' Read attestations from a CSV (years as integers, BC negative).
hm_read <- function(path, columns = list()) {
  df <- read.csv(path, colClasses = "character", encoding = "UTF-8", check.names = FALSE,
                 na.strings = character(0))
  f <- c("id", "name", "patronym", "place", "date_from", "date_to", "role", "source")
  col <- setNames(f, f); col[names(columns)] <- unlist(columns)
  get <- function(k) if (col[[k]] %in% names(df)) trimws(df[[col[[k]]]]) else rep("", nrow(df))
  out <- data.frame(id = get("id"), name = get("name"), patronym = get("patronym"), place = get("place"),
                    date_from = .year(get("date_from")), date_to = .year(get("date_to")),
                    role = get("role"), source = get("source"), stringsAsFactors = FALSE)
  out$id[!nzchar(out$id)] <- paste0("r", which(!nzchar(out$id)))
  out$date_from[is.na(out$date_from)] <- out$date_to[is.na(out$date_from)]
  out$date_to[is.na(out$date_to)] <- out$date_from[is.na(out$date_to)]
  out
}

.sgn <- function(p) sprintf("%+d", as.integer(p))

#' Score one pair. Returns NULL if the names differ, else list(points, items).
hm_score_pair <- function(a, b, s = hm_settings()) {
  pre <- !is.null(a$.k)
  ka <- if (pre) a$.k else hm_key(a$name, s$rules); kb <- if (pre) b$.k else hm_key(b$name, s$rules)
  items <- list()
  add <- function(p, t) items[[length(items) + 1]] <<- list(points = p, text = t)
  if (nzchar(ka) && ka == kb) {
    if ((if (pre) a$.p == b$.p else hm_plain(a$name) == hm_plain(b$name))) add(4, sprintf("same name (%s)", a$name))
    else add(3, sprintf("same name in two spellings (%s / %s)", a$name, b$name))
  } else if (nzchar(ka) && nzchar(kb) && hm_jaro_winkler(ka, kb) >= s$similar) {
    add(1, sprintf("similar names (%s / %s)", a$name, b$name))
  } else return(NULL)
  if (nzchar(a$patronym) && nzchar(b$patronym)) {
    pa <- if (pre) a$.pk else hm_key(a$patronym, s$rules); pb <- if (pre) b$.pk else hm_key(b$patronym, s$rules)
    if (pa == pb) add(4, sprintf("same father's name (%s)", a$patronym))
    else if (hm_jaro_winkler(pa, pb) >= s$similar)
      add(1, sprintf("similar father's names (%s / %s)", a$patronym, b$patronym))
    else add(-6, sprintf("different father's names (%s / %s)", a$patronym, b$patronym))
  }
  if (nzchar(a$place) && nzchar(b$place)) {
    if ((if (pre) a$.lk == b$.lk else hm_key(a$place, s$rules) == hm_key(b$place, s$rules))) add(2, sprintf("same place (%s)", a$place))
    else add(-1, sprintf("different places (%s / %s)", a$place, b$place))
  }
  if (!is.na(a$date_from) && !is.na(b$date_from)) {
    gap <- max(a$date_from, b$date_from) - min(a$date_to, b$date_to)
    if (gap <= 0) add(2, "dates overlap")
    else if (gap <= s$generation) add(0, sprintf("dates %d years apart, within one life", gap))
    else if (gap > s$lifespan) add(-8, sprintf("dates %d years apart, too far for one life", gap))
    else add(-4, sprintf("dates %d years apart, a generation or more", gap))
  }
  if (nzchar(a$role) && nzchar(b$role) &&
      (if (pre) a$.rk == b$.rk else hm_key(a$role, "plain") == hm_key(b$role, "plain")))
    add(1, sprintf("same role (%s)", a$role))
  if (nzchar(a$source) && nzchar(b$source) && tolower(trimws(a$source)) == tolower(trimws(b$source)))
    add(-6, sprintf("both in the same source (%s): two entries in one text are usually two people", a$source))
  list(points = sum(vapply(items, `[[`, 0, "points")), items = items)
}

#' 'likely' needs the score, the same name and the same father's name.
hm_band <- function(points, s = hm_settings(), items = NULL) {
  if (!is.null(items) && points >= s$likely) {
    texts <- vapply(items, `[[`, "", "text")
    if (!(any(startsWith(texts, "same name")) && any(startsWith(texts, "same father's name"))))
      return("possible")
  }
  if (points >= s$likely) "likely" else if (points >= s$possible) "possible" else "unlikely"
}

#' All pairs in one block scoring at least `minimum`, with their reasons.
hm_candidates <- function(recs, s = hm_settings(), minimum = NULL) {
  if (is.null(minimum)) minimum <- s$possible
  keys <- hm_key(recs$name, s$rules)
  pre <- list(.k = keys, .p = hm_plain(recs$name), .pk = hm_key(recs$patronym, s$rules),
              .lk = hm_key(recs$place, s$rules), .rk = hm_key(recs$role, "plain"))
  rows_l <- lapply(seq_len(nrow(recs)), function(i) c(as.list(recs[i, ]), lapply(pre, `[[`, i)))
  blocks <- split(seq_len(nrow(recs))[nzchar(keys)], substr(keys[nzchar(keys)], 1, s$block))
  rows <- list()
  for (g in blocks) {
    if (length(g) < 2) next
    for (i in seq_len(length(g) - 1)) for (j in (i + 1):length(g)) {
      a <- rows_l[[g[i]]]; b <- rows_l[[g[j]]]
      r <- hm_score_pair(a, b, s)
      if (is.null(r) || r$points < minimum) next
      rows[[length(rows) + 1]] <- data.frame(
        a = a$id, b = b$id, score = as.integer(r$points), band = hm_band(r$points, s, r$items),
        reasons = paste(vapply(r$items, function(it) paste(.sgn(it$points), it$text), ""), collapse = "; "),
        stringsAsFactors = FALSE)
    }
  }
  if (!length(rows)) return(data.frame(a = character(), b = character(), score = integer(),
                                       band = character(), reasons = character()))
  out <- do.call(rbind, rows)
  out[order(-out$score, out$a, out$b, method = "radix"), , drop = FALSE]
}

#' Build persons from 'same' decisions; report 'different' pairs joined by a chain.
hm_resolve <- function(recs, decisions) {
  ids <- recs$id
  parent <- setNames(ids, ids)
  find <- function(x) { while (parent[[x]] != x) x <- parent[[x]]; x }
  last <- list()
  for (k in seq_len(nrow(decisions))) {
    a <- decisions$a[k]; b <- decisions$b[k]
    if (!(a %in% ids && b %in% ids)) next
    pr <- sort(c(a, b), method = "radix")
    last[[paste(pr, collapse = "\r")]] <- list(a = pr[1], b = pr[2], decision = decisions$decision[k])
  }
  for (d in last) if (identical(d$decision, "same")) {
    ra <- find(d$a); rb <- find(d$b)
    if (ra != rb) {
      pair <- sort(c(ra, rb), method = "radix")
      parent[[pair[2]]] <- pair[1]
    }
  }
  root <- vapply(ids, find, "")
  roots <- unique(root); roots <- roots[order(match(roots, ids))]
  pid <- setNames(sprintf("P%05d", seq_along(roots)), roots)
  conflicts <- do.call(rbind, c(list(data.frame(a = character(), b = character(), person = character())),
    lapply(Filter(function(d) identical(d$decision, "different") && find(d$a) == find(d$b), last),
           function(d) data.frame(a = d$a, b = d$b, person = pid[[find(d$a)]]))))
  list(persons = data.frame(id = ids, person = unname(pid[root]), stringsAsFactors = FALSE),
       conflicts = conflicts)
}
