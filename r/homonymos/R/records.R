.fields <- c("id", "name", "patronym", "place", "date_from", "date_to", "role", "source")

.years <- function(v, column) {
  v <- trimws(as.character(v))
  v[is.na(v)] <- ""
  out <- suppressWarnings(as.integer(floor(as.numeric(v))))
  bad <- which(nzchar(v) & is.na(out))
  if (length(bad))
    .input_error(sprintf(paste("row %d: column %s: cannot read '%s' as a year",
                               "(write years as integers, BC negative, e.g. -238)"),
                         bad[1], column, v[bad[1]]))
  out
}

#' Attestations from a data frame
#'
#' Turns a table (one row per attestation) into the records Homonymos scores. Years are
#' integers, BC negative; a record with one year gets it as both its earliest and latest.
#' Anything that cannot be read is reported with its row, never silently dropped.
#'
#' @param df A data frame. Only a name column is required.
#' @param columns A named list mapping Homonymos fields (`id`, `name`, `patronym`,
#'   `place`, `date_from`, `date_to`, `role`, `source`) to the table's own column names,
#'   e.g. `list(patronym = "father")`.
#' @return A data frame with the eight fields first and the table's other columns after.
#'   Rows without an id get `r1`, `r2` ... by position.
#' @examples
#' hm_records(data.frame(nomen = c("Kallias", "Dionysios")), list(name = "nomen"))
#' @export
hm_records <- function(df, columns = list()) {
  unknown <- setdiff(names(columns), .fields)
  if (length(unknown))
    .input_error(sprintf("unknown field '%s' in the column mapping; the fields are %s",
                         sort(unknown)[1], paste(.fields, collapse = ", ")))
  col <- stats::setNames(.fields, .fields)
  col[names(columns)] <- unlist(columns)
  if (!col[["name"]] %in% names(df))
    .input_error(sprintf("no column '%s'; the columns are %s (use the column mapping to name yours)",
                         col[["name"]], paste(names(df), collapse = ", ")))
  n <- nrow(df)
  get <- function(k) {
    if (!col[[k]] %in% names(df)) return(rep("", n))
    v <- trimws(as.character(df[[col[[k]]]]))
    v[is.na(v)] <- ""
    v
  }
  id <- get("id")
  id[!nzchar(id)] <- paste0("r", which(!nzchar(id)))
  dup <- which(duplicated(id))
  if (length(dup))
    .input_error(sprintf("duplicate id '%s' in row %d (first in row %d)", id[dup[1]], dup[1], match(id[dup[1]], id)))
  df_from <- .years(get("date_from"), col[["date_from"]])
  df_to <- .years(get("date_to"), col[["date_to"]])
  df_from[is.na(df_from)] <- df_to[is.na(df_from)]
  df_to[is.na(df_to)] <- df_from[is.na(df_to)]
  rev <- which(!is.na(df_from) & df_from > df_to)
  if (length(rev))
    .input_error(sprintf("row %d: date_from %d is after date_to %d", rev[1], df_from[rev[1]], df_to[rev[1]]))
  out <- data.frame(id = id, name = get("name"), patronym = get("patronym"), place = get("place"),
                    date_from = df_from, date_to = df_to, role = get("role"), source = get("source"),
                    stringsAsFactors = FALSE)
  extra <- df[, setdiff(names(df), col), drop = FALSE]
  if (ncol(extra)) out <- cbind(out, extra, stringsAsFactors = FALSE)
  out
}

#' Read attestations from a CSV file
#'
#' @param path A UTF-8 CSV file (a byte-order mark is allowed).
#' @inheritParams hm_records
#' @return As for [hm_records()].
#' @examples
#' recs <- hm_read(system.file("extdata", "attestations.csv", package = "homonymos"))
#' head(recs[, c("id", "name", "patronym", "place")])
#' @export
hm_read <- function(path, columns = list()) {
  if (!file.exists(path)) .input_error(sprintf("%s: file not found", path))
  raw <- readBin(path, "raw", file.info(path)$size)
  if (all(raw %in% charToRaw(" \t\r\n")))
    .input_error(sprintf("%s: the file is empty", path))
  if (!stri_enc_isutf8(raw))
    .input_error(sprintf("%s: not UTF-8 text; save the file as UTF-8 CSV", path))
  df <- read.csv(path, colClasses = "character", fileEncoding = "UTF-8-BOM", check.names = FALSE,
                 na.strings = character(0), encoding = "UTF-8")
  hm_records(df, columns)
}
