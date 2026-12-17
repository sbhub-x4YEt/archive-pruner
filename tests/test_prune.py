"""Tests for archive pruning plans and the CLI wrapper."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from archive_prune import plan
from archive_prune.cli import main


def stamp(days_ago: float) -> float:
    moment = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return moment.timestamp()


def make_archive(directory: Path, name: str, days_ago: float, size: int = 10) -> Path:
    path = directory / name
    path.write_bytes(b"p" * size)
    os.utime(path, (stamp(days_ago), stamp(days_ago)))
    return path


class ParseAgeTest(unittest.TestCase):
    def test_days(self):
        self.assertEqual(plan.parse_age("30d"), timedelta(days=30))

    def test_hours(self):
        self.assertEqual(plan.parse_age("12h"), timedelta(hours=12))

    def test_weeks(self):
        self.assertEqual(plan.parse_age("2w"), timedelta(weeks=2))

    def test_rejects_unknown_suffix(self):
        with self.assertRaises(plan.DurationError):
            plan.parse_age("30y")

    def test_rejects_zero(self):
        with self.assertRaises(plan.DurationError):
            plan.parse_age("0d")


class SplitTest(unittest.TestCase):
    def test_keeps_newest_aged_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_archive(root, "old-a.json", 40)
            make_archive(root, "old-b.json", 20)
            make_archive(root, "fresh.json", 1)
            kept, doomed = plan.split(plan.collect(root), timedelta(days=10), 1)
            self.assertEqual([item.path.name for item in kept], ["old-b.json"])
            self.assertEqual([item.path.name for item in doomed], ["old-a.json"])

    def test_skips_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = make_archive(root, "target.json", 5)
            (root / "link.json").symlink_to(target)
            names = [item.path.name for item in plan.collect(root)]
            self.assertEqual(names, ["target.json"])


class CliTest(unittest.TestCase):
    def test_dry_run_leaves_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_archive(root, "old.json", 40)
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), "--older-than", "30d", "--keep", "0", "--dry-run"])
            self.assertEqual(code, 0)
            self.assertIn("would free", buffer.getvalue())
            self.assertTrue((root / "old.json").exists())

    def test_json_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_archive(root, "old.json", 40)
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = main([str(root), "--older-than", "30d", "--keep", "0", "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(payload["removed"], ["old.json"])
            self.assertEqual(payload["bytes_freed"], 10)

    def test_bad_age_exits_two(self):
        with redirect_stderr(io.StringIO()):
            code = main([".", "--older-than", "soon"])
        self.assertEqual(code, 2)
