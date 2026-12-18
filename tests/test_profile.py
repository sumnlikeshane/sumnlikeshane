"""Publication safeguards and API pagination; no network required."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_github_data import api, connection
from refresh import build, promote
from validate_profile import validate_data


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "data/github.json").read_text())
        self.config = json.loads((ROOT / "data/profile.json").read_text())

    def test_real_snapshot_and_all_four_variants_build(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            build(self.config, self.data, stage)
            self.assertEqual(len(list((stage/"assets/analytics").glob("*.svg"))), 4)
            self.assertIn(f"{self.data['metrics']['commits']} public commit contributions", (stage/"README.md").read_text())

    def test_incomplete_or_fabricated_calendar_rejected(self):
        for mutation in [lambda d: d["calendar"].pop(),
                         lambda d: d["metrics"].update(contributions=99999),
                         lambda d: d["calendar"][0].update(count=-1),
                         lambda d: d["metrics"].update(prs_opened=999)]:
            data = copy.deepcopy(self.data)
            mutation(data)
            with self.assertRaises(ValueError):
                validate_data(data)

    def test_unverified_merged_status_rejected(self):
        data = copy.deepcopy(self.data)
        data["upstream"][0]["merged_at"] = None
        data["upstream"][0]["status"] = "Merged PR"
        with self.assertRaises(ValueError):
            validate_data(data)

    def test_graphql_errors_are_failures_not_zero_data(self):
        result = type("Result", (), {"returncode": 0, "stdout": '{"data":null,"errors":[{"message":"no access"}]}'})()
        with patch("fetch_github_data.subprocess.run", return_value=result), patch("fetch_github_data.time.sleep"):
            with self.assertRaises(RuntimeError):
                api("graphql", {"query": "query {viewer {login}}"})

    def test_connections_paginate_completely(self):
        def page(nodes, more, cursor):
            return {"data": {"user": {"contributionsCollection": {"issueContributions": {
                "totalCount": 2, "nodes": nodes, "pageInfo": {"hasNextPage": more, "endCursor": cursor}}}}}}
        items = [{"issue": {"repository": {"nameWithOwner": "public/repo", "isPrivate": False}}}]
        with patch("fetch_github_data.api", side_effect=[page(items, True, "next"), page(items, False, "last")]) as mocked:
            self.assertEqual(len(connection("user", "from", "to", "issueContributions", "issue")), 2)
            self.assertEqual(mocked.call_args_list[1].args[1]["cursor"], "next")

    def test_failed_generation_preserves_previous_dashboard(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"README.md").write_text("previous valid profile")
            stage = root/"stage"
            stage.mkdir()
            broken = copy.deepcopy(self.data)
            broken["calendar"] = []
            with self.assertRaises(ValueError):
                build(self.config, broken, stage)
            self.assertEqual((root/"README.md").read_text(), "previous valid profile")

    def test_promotion_rolls_back_on_io_failure(self):
        import os
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/"root"
            stage = Path(temp)/"stage"
            root.mkdir();stage.mkdir()
            for name in ["a", "b"]:
                (root/name).write_text("old")
                (stage/name).write_text("new")
            original = os.replace
            calls = []
            def fail_second(src, dst):
                calls.append(src)
                if len(calls) == 2:
                    raise OSError("simulated disk error")
                original(src, dst)
            with patch("refresh.os.replace", side_effect=fail_second):
                with self.assertRaises(OSError):
                    promote(stage, root)
            self.assertEqual((root/"a").read_text(), "old")
            self.assertEqual((root/"b").read_text(), "old")


if __name__ == "__main__":
    unittest.main()
