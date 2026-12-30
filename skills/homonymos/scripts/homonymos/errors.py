"""Errors raised by Homonymos.

Every error a user can cause with their own data is an :class:`InputError`, and its
message says where the problem is (file, row, column) and what was found, so the
command line can print it in one line without a traceback.
"""

from __future__ import annotations

__all__ = ["HomonymosError", "InputError"]


class HomonymosError(Exception):
    """Base class for all Homonymos errors."""


class InputError(HomonymosError, ValueError):
    """A problem in the user's data or options: a missing column, an unreadable year, a bad decision."""
