# The Homonymos method

## Names

A name is reduced to a key. Case and accents are removed, a Greek rough breathing is
written as *h*, Greek letters are transliterated, and only the letters a–z are kept.
Under the classical rules (the default) Latin endings are then brought to their Greek
forms (*-ius* to *-ios*, *-us* to *-os*, *-um* to *-on*, if at least three letters stand
before the ending), and these letter groups are merged, in this order: ph→f, th→t,
ch→k, rh→r, c→k, y→i, ae→ai, oe→oi, ou→u, ei→i, j→i. Under both rules doubled letters
are collapsed.

So Διονύσιος, Dionysios and Dionysius share one key. Two names with the same key are
the same name. Two keys whose Jaro–Winkler similarity is at least 0.92 are similar
names (Theodoros and Theodotos).

## Which records are compared

Only records whose keys share their first three letters (one *block*) are compared.

## Points

| Evidence | Points |
| --- | --- |
| same name as written (or transliterated) | +4 |
| same name in two spellings | +3 |
| similar names | +1 |
| same father's name / similar / different | +4 / +1 / −6 |
| same place / different place | +2 / −1 |
| dates overlap | +2 |
| dates up to 30 years apart (one generation) | 0 |
| dates 31–80 years apart | −4 |
| dates more than 80 years apart (beyond one life) | −8 |
| same role | +1 |
| both in the same source | −6 |

Evidence missing on either side counts neither way. Names that are neither the same
nor similar are not scored.

## Bands

- **likely**: 8 points or more, *and* the same name (or two spellings of it), *and* the
  same father's name. Homonymy alone cannot produce both.
- **possible**: 4 points or more, or 8 or more without both of those.
- **unlikely**: below 4. Not proposed unless asked for with `--min-score`.

## Persons

Persons are built from `same` decisions only: if a is b and b is c, a is c. The last
decision on a pair counts. A `different` decision splits nothing; if a chain of `same`
decisions joins two records someone marked `different`, the pair is reported as a
conflict. Persons are numbered P00001, P00002 … in the order of first appearance.
