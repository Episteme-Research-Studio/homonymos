"""Homonymos: are these attestations the same person?"""
__version__ = "0.1.0"

from .core import (Record, Settings, band, candidates, jaro_winkler, name_key, plain,  # noqa: F401
                   read_decisions, read_records, resolve, score_pair)
