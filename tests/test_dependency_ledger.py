# SPDX-License-Identifier: MIT
"""Exercise the offline checker with the repository documents and isolated copies."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tools import check_dependency_ledger as checker


class DependencyLedgerTests(unittest.TestCase):
    def setUp(self):
        self.registry = checker.load_document(checker.DOCS / "upstreams.json")
        self.ledger = checker.load_document(checker.DOCS / "dependency-ledger.json")
        self.project = self.ledger["projects"][0]
        self.record = self.project["evidence"][-1]

    def run_checker(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = checker.main(args)
        return code, out.getvalue(), err.getvalue()

    def check_copies(self, error=None):
        with tempfile.TemporaryDirectory() as folder:
            registry = Path(folder) / "registry.json"
            ledger = Path(folder) / "ledger.json"
            registry.write_text(json.dumps(self.registry), encoding="utf-8")
            ledger.write_text(json.dumps(self.ledger), encoding="utf-8")
            result = self.run_checker("--upstreams", str(registry), "--ledger", str(ledger))
        if error is None:
            self.assert_success(result)
        else:
            code, out, err = result
            self.assertNotEqual(code, 0)
            self.assertEqual(out, "")
            self.assertIn(error, err)

    def assert_success(self, result):
        projects = self.ledger["projects"]
        count = sum(len(p["evidence"]) for p in projects)
        summary = f"OK: {len(projects)} projects, {count} primary evidence records\n"
        self.assertEqual(result, (0, summary, ""))

    def test_repository_documents(self):
        self.assert_success(self.run_checker())

    def test_reordering_shared_revision_and_additional_sources(self):
        # Another registry entry can refer to the same snapshot.
        upstream = next(
            p for p in self.registry["projects"] if p["name"] == self.project["name"]
        )
        self.registry["projects"] = [upstream, dict(upstream, name="Other")]
        self.ledger["projects"] = [dict(self.project, name="Other"), self.project]
        self.project["evidence_revision"]["additional_sources"] = ["https://example.org"]
        self.project["additional_revisions"] = [{"sha": "f" * 40, "evidence": []}]
        self.check_copies()

    def test_missing_and_extra_projects(self):
        removed = self.ledger["projects"].pop()
        self.check_copies(f"missing project {removed['name']!r}")
        self.ledger["projects"].append(removed)
        removed = self.registry["projects"].pop()
        self.check_copies(f"extra project {removed['name']!r}")

    def test_duplicate_names_in_either_document(self):
        for document in (self.registry, self.ledger):
            projects = document["projects"]
            projects.append(projects[0])
            self.check_copies(f"duplicate name {projects[0]['name']!r}")
            projects.pop()

    def test_changed_url(self):
        self.project["upstream_url"] = "https://example.org/wrong"
        self.check_copies("upstream_url")

    def test_unknown_classifications(self):
        for field in ("status", "obligation_profile"):
            original = self.project[field]
            self.project[field] = "undefined"
            self.check_copies(field)
            self.project[field] = original

    def test_bad_sha(self):
        for sha in ("a" * 39, "a" * 41, "g" * 40, None):
            with self.subTest(sha=sha):
                self.project["evidence_revision"]["sha"] = sha
                self.check_copies("evidence_revision.sha")

    def test_missing_primary_evidence(self):
        self.project["evidence"] = []
        self.check_copies("evidence")

    def test_mismatched_revision(self):
        revision = self.record["revision"]
        self.record["revision"] = ("0" if revision[0] != "0" else "1") + revision[1:]
        self.check_copies(".revision")

    def test_evidence_url_uses_snapshot_repository(self):
        self.project["evidence_revision"]["repository"] = "https://example.org/wrong"
        self.check_copies(".url")

    def test_evidence_path_and_url(self):
        for path in ("", "  ", "../LICENSE", "/LICENSE", "wrong-file"):
            with self.subTest(path=path):
                self.record["path"] = path
                self.check_copies("path")

    def test_malformed_record(self):
        self.project["evidence"] = [None]
        self.check_copies("evidence[0]")

    def test_malformed_json_identifies_file(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            code, _, err = self.run_checker("--ledger", str(bad))
        self.assertNotEqual(code, 0)
        self.assertIn("bad.json", err)
