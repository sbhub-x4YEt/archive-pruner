"""Scanning and selection helpers for the archive pruner."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

_DURATION = re.compile(r"^(?P<value>\d+)(?P<unit>[smhdw])$")
_UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}


class DurationError(ValueError):
    """Raised when an age expression cannot be parsed."""


def parse_age(text: str) -> timedelta:
    match = _DURATION.match(text.strip().lower())
    if match is None:
        raise DurationError(f"unrecognised age {text!r}; use forms like 30d or 12h")
    value = int(match.group("value"))
    if value <= 0:
        raise DurationError("age must be greater than zero")
    return timedelta(seconds=value * _UNITS[match.group("unit")])


@dataclass(frozen=True)
class Candidate:
    """A regular file found inside the archive directory."""

    path: Path
    size: int
    mtime: float


def collect(directory: Path) -> list[Candidate]:
    """Return regular files in ``directory``, skipping links and subdirs."""
    found: list[Candidate] = []
    for entry in sorted(directory.iterdir()):
        if entry.is_symlink() or not entry.is_file():
            continue
        stat = entry.stat()
        found.append(Candidate(path=entry, size=stat.st_size, mtime=stat.st_mtime))
    return found


def split(
    candidates: list[Candidate],
    older_than: timedelta,
    keep: int,
    now: datetime | None = None,
) -> tuple[list[Candidate], list[Candidate]]:
    """Return (protected, doomed) for files older than ``older_than``."""
    reference = now or datetime.now(timezone.utc)
    cutoff = reference.timestamp() - older_than.total_seconds()
    aged = [item for item in candidates if item.mtime < cutoff]
    aged.sort(key=lambda item: (item.mtime, item.path.name), reverse=True)
    return aged[:keep], aged[keep:]
