# archive-pruner

Archive cleanup for webhook payload dumps. Deletes files older than a
threshold but always leaves the newest few in place, so a broken replay
window never wipes payloads you still need.

## Quick start

    python -m archive_prune ./archive --older-than 30d --keep 3 --dry-run

Drop `--dry-run` once the plan looks right.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `directory` | required | folder holding the archive files |
| `--older-than AGE` | `30d` | minimum age before a file is eligible |
| `--keep N` | `3` | newest eligible files to protect |
| `--dry-run` | off | print the plan, unlink nothing |
| `--json` | off | emit the plan as one JSON object |

Age accepts `s`, `m`, `h`, `d`, `w` suffixes: `90m`, `12h`, `30d`, `2w`.
A zero-length age is rejected.

## Sample run

    $ python -m archive_prune ./archive --older-than 7d --keep 2
    remove hooks-2024-03-01.json (412 bytes)
    remove hooks-2024-03-02.json (388 bytes)
    freed 800 bytes across 2 file(s)

With `--json`:

    $ python -m archive_prune ./archive --older-than 7d --keep 2 --json
    {
      "dry_run": false,
      "kept": [
        "hooks-2024-03-09.json",
        "hooks-2024-03-08.json"
      ],
      "removed": [
        "hooks-2024-03-02.json",
        "hooks-2024-03-01.json"
      ],
      "bytes_freed": 800
    }

## Exit codes

| Code | Reason |
| --- | --- |
| `0` | plan printed, deletions applied unless dry run |
| `2` | bad age, negative `--keep`, or missing directory |

## Tests

    python -m unittest discover -s tests -v

Only regular files are considered; symlinks and subdirectories are skipped.
