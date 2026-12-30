.jw_cache <- new.env(hash = TRUE, parent = emptyenv())

.jw <- function(a, b) {
  x <- strsplit(a, "")[[1]]
  y <- strsplit(b, "")[[1]]
  la <- length(x)
  lb <- length(y)
  if (!la || !lb) return(0)
  window <- max(max(la, lb) %/% 2 - 1, 0)
  ma <- logical(la)
  mb <- logical(lb)
  m <- 0
  for (i in seq_len(la)) {
    lo <- max(1, i - window)
    hi <- min(i + window, lb)
    if (lo > hi) next
    for (j in lo:hi) {
      if (!mb[j] && x[i] == y[j]) {
        ma[i] <- TRUE
        mb[j] <- TRUE
        m <- m + 1
        break
      }
    }
  }
  if (!m) return(0)
  t <- sum(x[ma] != y[mb]) / 2
  jaro <- (m / la + m / lb + (m - t) / m) / 3
  p <- 0
  for (k in seq_len(min(4, la, lb))) {
    if (x[k] != y[k]) break
    p <- p + 1
  }
  round(jaro + p * 0.1 * (1 - jaro), 6)
}

#' Jaro-Winkler similarity of two strings
#'
#' The standard measure (prefix weight 0.1, at most four prefix letters), rounded to six
#' decimal places so that the R and Python versions agree exactly.
#'
#' @param a,b Single strings, normally name keys from [hm_key()].
#' @return A number between 0 (nothing shared) and 1 (equal).
#' @examples
#' hm_jaro_winkler("martha", "marhta")
#' @export
hm_jaro_winkler <- function(a, b) {
  if (identical(a, b)) return(1)
  ck <- paste(a, b, sep = "\r")
  hit <- .jw_cache[[ck]]
  if (!is.null(hit)) return(hit)
  v <- .jw(a, b)
  assign(ck, v, envir = .jw_cache)
  v
}
