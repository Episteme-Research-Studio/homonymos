"""A synthetic table of attestations for cross-checking the Python and R ports:
Greek names in Latin and Greek script, Roman names with praenomina, filiations, tribes,
freedmen's marks, abbreviated nomina and long and short forms, missing fields and
shared sources."""

import csv
import random
import sys

random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 7)
names = [
    "Dionysios",
    "Διονύσιος",
    "Dionysius",
    "Apollonios",
    "Apollonius",
    "Ἀπολλώνιος",
    "Hermias",
    "Ἑρμίας",
    "Aristeides",
    "Aristides",
    "Theodotos",
    "Theodoros",
    "Philippos",
    "Philippus",
    "Menippos",
    "Menekrates",
    "Kallikrates",
    "Callicrates",
    "Artemidoros",
    "Ἀρτεμίδωρος",
    "Zenon",
    "Zeno",
    "Nikias",
    "Hekataios",
    "Hecataeus",
    "Ῥόδιππος",
    "Rhodippos",
    "Antigonos",
    "Antipatros",
    "Leon",
    "Leonides",
    "Leonidas",
]
praenomina = ["C.", "L.", "M.", "Q.", "Ti.", "Tib.", "Cn.", "M'.", "Sex.", "Gaius", "Γάιος", "Μᾶρκος", ""]
nomina = [
    "Iulius",
    "Iul.",
    "Ἰούλιος",
    "Claudius",
    "Cl.",
    "Baebius",
    "Βαίβιος",
    "Aurelius",
    "Aur.",
    "Flavius",
    "Fl.",
]
cognomina = ["Rufus", "Ῥοῦφος", "Hispanus", "Celer", "Paternus", "Secundus", "Silo", "Marcellus"]
marks = ["", "", "", "C. f.", "L. f.", "M. f. Q. n.", "C. l.", "C. f. Fab.", "L. f. Quir."]


def roman() -> str:
    cog = random.sample(cognomina, random.choice([0, 1, 1, 2, 3]))
    bits = [random.choice(praenomina), random.choice(nomina), random.choice(marks), *cog]
    if random.random() < 0.1:  # a man named by his cognomen alone
        bits = [random.choice(cognomina)]
    return " ".join(b for b in bits if b)


places = [
    "Rhodes",
    "Ῥόδος",
    "Kos",
    "Iasos",
    "Knidos",
    "Myndos",
    "Mylasa",
    "Kaunos",
    "Caunus",
    "Stratonikeia",
    "Miletos",
    "",
]
roles = ["priest", "ambassador", "stephanephoros", "", "", ""]
n = int(sys.argv[1])
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow(["id", "name", "patronym", "place", "date_from", "date_to", "role", "source"])
for i in range(1, n + 1):
    y = random.randint(-500, 0)
    span = random.choice([0, 0, 10, 20, 50])
    w.writerow(
        [
            f"s{i:05d}",
            random.choice(names) if random.random() < 0.5 else roman(),
            random.choice([*names, "", ""]),
            random.choice(places),
            y if random.random() > 0.1 else "",
            y + span if random.random() > 0.1 else "",
            random.choice(roles),
            f"doc {random.randint(1, n // 4)}" if random.random() > 0.2 else "",
        ]
    )
