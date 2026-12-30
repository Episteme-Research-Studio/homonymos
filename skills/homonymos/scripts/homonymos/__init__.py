"""Homonymos: are these attestations the same person?

Transparent record linkage for prosopography, archives and genealogy. Pairs are
proposed with a stated reason for every point, a person decides, the decisions are
logged, and persons are built from the decisions alone.

    >>> from homonymos import read_records, candidates
    >>> pairs = candidates(read_records("attestations.csv"))  # doctest: +SKIP

The modules, in the order of the method:

- :mod:`homonymos.names` and :mod:`homonymos.similarity`: comparing names
- :mod:`homonymos.records`: reading attestations
- :mod:`homonymos.scoring`: the evidence and its points
- :mod:`homonymos.pairs`: blocking and candidate pairs
- :mod:`homonymos.decisions` and :mod:`homonymos.review`: the reviewer's log
- :mod:`homonymos.resolve`: building persons
- :mod:`homonymos.reconcile`: the OpenRefine service
"""

from __future__ import annotations

__version__ = "0.2.0"

from .decisions import DECISIONS, Decision, DecisionLog, read_decisions
from .errors import HomonymosError, InputError
from .names import name_key, plain
from .pairs import Candidate, blocks, candidates
from .records import Record, read_records, records_from_rows
from .resolve import Resolution, resolve
from .scoring import Band, Evidence, Kind, Score, band, score_pair
from .settings import DEFAULT, Settings
from .similarity import jaro_winkler

__all__ = [
    "DECISIONS",
    "DEFAULT",
    "Band",
    "Candidate",
    "Decision",
    "DecisionLog",
    "Evidence",
    "HomonymosError",
    "InputError",
    "Kind",
    "Record",
    "Resolution",
    "Score",
    "Settings",
    "__version__",
    "band",
    "blocks",
    "candidates",
    "jaro_winkler",
    "name_key",
    "plain",
    "read_decisions",
    "read_records",
    "records_from_rows",
    "resolve",
    "score_pair",
]
