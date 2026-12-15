"""Prune old archive files while keeping the newest few."""

from archive_prune.plan import DurationError, collect, parse_age, split

__all__ = ["DurationError", "collect", "parse_age", "split"]
__version__ = "0.2.0"
