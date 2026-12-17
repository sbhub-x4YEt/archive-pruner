"""Command line entry point for the archive pruner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from archive_prune.plan import DurationError, collect, parse_age, split


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="archive-prune",
        description="Delete archives older than a threshold, keeping the newest few.",
    )
    parser.add_argument("directory", type=Path, help="directory holding archive files")
    parser.add_argument(
        "--older-than",
        default="30d",
        metavar="AGE",
        help="minimum age before a file is eligible (e.g. 30d, 12h, 90m)",
    )
    parser.add_argument(
        "--keep",
        type=int,
        default=3,
        metavar="N",
        help="newest eligible files to protect (default: 3)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the plan without unlinking anything",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit the plan as a single JSON object",
    )
    return parser


def plan_report(directory: Path, older_than, keep: int, now=None):
    if keep < 0:
        raise ValueError("--keep must be zero or greater")
    if not directory.is_dir():
        raise NotADirectoryError(f"not a directory: {directory}")
    return split(collect(directory), older_than, keep, now=now)


def render_text(doomed, freed: int, dry_run: bool) -> str:
    lines = [f"remove {item.path.name} ({item.size} bytes)" for item in doomed]
    verb = "would free" if dry_run else "freed"
    lines.append(f"{verb} {freed} bytes across {len(doomed)} file(s)")
    return "\n".join(lines)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        older_than = parse_age(args.older_than)
        survivors, doomed = plan_report(args.directory, older_than, args.keep)
    except (DurationError, OSError, ValueError) as exc:
        print(f"archive-prune: {exc}", file=sys.stderr)
        return 2
    freed = sum(item.size for item in doomed)
    if args.json:
        payload = {
            "dry_run": args.dry_run,
            "kept": [item.path.name for item in survivors],
            "removed": [item.path.name for item in doomed],
            "bytes_freed": freed,
        }
        print(json.dumps(payload, indent=2))
    else:
        print(render_text(doomed, freed, args.dry_run))
    if not args.dry_run:
        for item in doomed:
            item.path.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
