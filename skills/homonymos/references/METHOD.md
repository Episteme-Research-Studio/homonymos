# The Homonymos method (version 0.2)

## Names

**Reading a name.** Under the classical rules (the default) a Roman name is read as an
epigrapher reads it:

- a **praenomen** at the start, abbreviated (*C.*, *Cn.*, *Ti.*, *M'.*, *Sex.*; *Tib.* is
  read as *Ti.*, *G.* as *C.*) or written out in Latin or Greek (*Gaius*, *Γάιος*,
  *Μᾶρκος*), provided more of the name follows;
- a **filiation** (*C. f.*, son of Gaius; *L. n.*, grandson of Lucius), whose first
  praenomen is the father's;
- a **freedman's mark** (*L. l.*, freedman of Lucius), noted, but giving no father;
- a **tribe** (*Fab.*, *Gal.*, *Quir.*, *Ser.* and the other 35), dropped;
- the **name proper**: nomen and cognomina, with common nomen abbreviations written out
  (*Aur.* Aurelius, *Fl.* Flavius, *Cl.* Claudius, *Iul.* Iulius, *Ael.*, *Ant.*,
  *Corn.*, *Pomp.*, *Sept.*, *Ulp.*, *Val.*).

A Greek name has no praenomen and passes through whole. Under the plain rules (for
modern names) the name proper is simply the words.

**Keying a name.** Each word of the name proper is reduced to a key: case and accents
removed, a Greek rough breathing written as *h*, Greek letters transliterated, and only
the letters a–z kept. Under the classical rules each word's Latin ending is brought to
its Greek form (*-ius* to *-ios*, *-us* to *-os*, *-um* to *-on*, if at least three
letters stand before it) and these letter groups are merged, in this order: ph→f, th→t,
ch→k, rh→r, c→k, y→i, ae→ai, oe→oi, ou→u, ei→i, j→i. The words' keys are joined and
doubled letters collapsed.

So Διονύσιος, Dionysios and Dionysius share one key, and so do *C. Iulius C. f. Fab.
Rufus*, *C. Iul. Rufus* and *Γάιος Ἰούλιος Ῥοῦφος* (Iulius Rufus).

## Which records are compared

Two records are compared if the keys of their names proper share their first three
letters, or, under the classical rules, if their names share a part, so that
*Pacatianus* meets *Claudius Sollemnius Pacatianus*. Each pair is compared once.

## Points

| Evidence | Points |
| --- | --- |
| same name as written (or transliterated) | +4 |
| same name in two spellings | +3 |
| one name within the other, two parts or more (*Baebius Hispanus* within *Baebius Hispanus Marcellus Silo*) | +3 |
| similar names (Jaro–Winkler 0.92 or more) | +1 |
| one name part shared and nothing else of the name (*Paternus* / *C. Ovinius Paternus*) | +1 |
| same praenomen / different praenomen | +1 / −4 |
| same father's name / similar / different | +4 / +1 / −6 |
| same filiation / different filiation (only where a father's name is not given on both sides) | +1 / −6 |
| one freeborn (*C. f.*), one freed (*C. l.*) | −6 |
| same place / different place | +2 / −1 |
| dates overlap | +2 |
| dates up to 30 years apart (one generation) | 0 |
| dates 31–80 years apart | −4 |
| dates more than 80 years apart (beyond one life) | −8 |
| same role | +1 |
| both in the same source | −6 |

Evidence missing on either side counts neither way. Names that are neither the same nor
similar, nor one within the other, are not scored. Names that share only some parts
(*Asinius Rufus* / *Pomponius Rufus*) are not scored either: a different nomen is a
different family, unless the person knows of an adoption.

## Bands

- **likely**: 8 points or more, *and* the same name proper (or two spellings of it),
  *and* the same father's name. A filiation does not count here: it gives only the
  father's praenomen, which thousands of fathers share. Homonymy alone cannot produce
  both.
- **possible**: 4 points or more, or 8 or more without both of those.
- **unlikely**: below 4. Not proposed unless asked for with `--min-score`; `--min-score 2`
  casts the wide net for men known by a single cognomen, at the cost of a much longer
  list.

## Persons

Persons are built from `same` decisions only: if a is b and b is c, a is c. The last
decision on a pair counts. A `different` decision splits nothing; if a chain of `same`
decisions joins two records someone marked `different`, the pair is reported as a
conflict. Persons are numbered P00001, P00002 … in the order of first appearance.
