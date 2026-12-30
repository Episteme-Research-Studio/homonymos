"""String similarity: Jaro-Winkler, written out so that the R port can follow it step by step."""

from __future__ import annotations

from functools import lru_cache

__all__ = ["jaro_winkler"]

PREFIX_SCALE = 0.1  # Winkler's standard weight for a shared prefix
PREFIX_MAX = 4  # at most four prefix letters count
DIGITS = 6  # results are rounded, so that Python and R agree exactly


@lru_cache(maxsize=1_000_000)
def jaro_winkler(a: str, b: str) -> float:
    """Return the Jaro-Winkler similarity of two strings, between 0 (nothing shared) and 1 (equal).

    Args:
        a: First string (normally a name key).
        b: Second string.

    Returns:
        The similarity, rounded to six decimal places.

    Examples:
        >>> jaro_winkler("martha", "marhta")
        0.961111
    """
    if a == b:
        return 1.0
    la, lb = len(a), len(b)
    if not la or not lb:
        return 0.0
    window = max(max(la, lb) // 2 - 1, 0)
    used_a, used_b = [False] * la, [False] * lb
    matches = 0
    for i in range(la):
        for j in range(max(0, i - window), min(i + window + 1, lb)):
            if not used_b[j] and a[i] == b[j]:
                used_a[i] = used_b[j] = True
                matches += 1
                break
    if not matches:
        return 0.0
    seq_a = [a[i] for i in range(la) if used_a[i]]
    seq_b = [b[j] for j in range(lb) if used_b[j]]
    transpositions = sum(x != y for x, y in zip(seq_a, seq_b, strict=True)) / 2
    jaro = (matches / la + matches / lb + (matches - transpositions) / matches) / 3
    prefix = 0
    for x, y in zip(a[:PREFIX_MAX], b[:PREFIX_MAX], strict=False):
        if x != y:
            break
        prefix += 1
    return round(jaro + prefix * PREFIX_SCALE * (1 - jaro), DIGITS)
