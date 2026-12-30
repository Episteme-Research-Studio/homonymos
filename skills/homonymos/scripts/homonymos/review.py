"""The review session: show each undecided pair, ask for a judgement, log it at once.

Input and output are passed in as functions, so a session can be driven by a terminal,
by tests, or by another interface without changing this module.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Iterable, Mapping

from .decisions import Decision, DecisionLog
from .records import Record

__all__ = ["ANSWERS", "describe", "review"]

#: Keys a reviewer can press, and what they mean.
ANSWERS: dict[str, str] = {"s": "same", "d": "different", "u": "unsure", "q": "quit"}


def describe(r: Record) -> str:
    """Return one line describing a record for the reviewer."""
    when = (
        "?"
        if r.date_from is None
        else (str(r.date_from) if r.date_from == r.date_to else f"{r.date_from}..{r.date_to}")
    )
    return (
        f"{r.id:>8}  {r.name}  son of {r.patronym or '?'}  · {r.place or '?'}  · {when}"
        f"  · {r.role or '-'}  · {r.source or '-'}"
    )


def review(
    records: Mapping[str, Record],
    candidates: Iterable[Mapping[str, str]],
    log: DecisionLog,
    *,
    ask: Callable[[str], str],
    say: Callable[[str], None],
    by: str,
    now: Callable[[], str] | None = None,
) -> int:
    """Run a review session over the candidates not yet in the log.

    Args:
        records: Records by id.
        candidates: Rows of a candidates table (``a``, ``b``, ``score``, ``band``, ``reasons``).
        log: Where decisions are appended, one at a time, as they are made.
        ask: Shows a prompt and returns the answer; raising :class:`EOFError` ends the session.
        say: Shows a line.
        by: The reviewer's name, for the log.
        now: Returns the current time as text; defaults to local time in ISO 8601.

    Returns:
        How many decisions were logged.
    """
    clock = now or (lambda: dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    rows = list(candidates)
    done = {d.pair for d in log.read()}
    todo = [c for c in rows if tuple(sorted((c["a"], c["b"]))) not in done]
    say(
        f"{len(todo)} pairs to decide ({len(rows) - len(todo)} already decided). "
        "Answer s = same, d = different, u = unsure, q = quit.\n"
    )
    logged = 0
    try:
        for c in todo:
            for rid in (c["a"], c["b"]):
                say("  " + describe(records[rid]))
            say(f"  score {c['score']} ({c['band']}): {c['reasons']}")
            answer = ""
            while answer not in ANSWERS:
                answer = ask("  same / different / unsure / quit? ").strip().lower()[:1]
            if answer == "q":
                break
            note = ask("  note (why; enter to skip): ").strip()
            log.append(Decision(c["a"], c["b"], ANSWERS[answer], note=note, by=by, when=clock()))
            logged += 1
            say("")
    except EOFError:
        say("")
    return logged
