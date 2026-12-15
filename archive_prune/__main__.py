"""Allow ``python -m archive_prune``."""

from archive_prune.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
