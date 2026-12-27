"""Integration tests for the baseline-based upstream sync engine (stdlib only)."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

SOURCE_SCRIPT = pathlib.Path(__file__).with_name("upstream_sync.py")


def run_git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    ).stdout.strip()


class BaselineSyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="morphe-sync-test-")
        self.root = pathlib.Path(self.temp.name)
        (self.root / "scripts").mkdir()
        (self.root / ".github").mkdir()
        shutil.copy2(SOURCE_SCRIPT, self.root / "scripts" / "upstream_sync.py")

        run_git(self.root, "init", "-b", "main")
        run_git(self.root, "config", "user.name", "Sync Test")
        run_git(self.root, "config", "user.email", "sync-test@example.invalid")

        self.write("shared.txt", "alpha\nbase-middle\nomega\n")
        self.write("remove-me.txt", "baseline file\n")
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-m", "baseline")
        self.baseline = run_git(self.root, "rev-parse", "HEAD")

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, value):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value, encoding="utf-8")

    def prepare_refs(self, local_edit, upstream_edit):
        run_git(self.root, "switch", "-c", "upstream-work", self.baseline)
        upstream_edit(self)
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-m", "upstream update")
        upstream = run_git(self.root, "rev-parse", "HEAD")

        run_git(self.root, "switch", "-c", "local-work", self.baseline)
        local_edit(self)
        run_git(self.root, "add", "-A")
        run_git(self.root, "commit", "-m", "local customization")
        run_git(self.root, "update-ref", "refs/remotes/upstream/main", upstream)

        config = {
            "schema_version": 1,
            "upstream_repository": "MorpheApp/morphe-patches-template",
            "upstream_branch": "main",
            "baseline_commit": self.baseline,
            "baseline_established_at": "test",
            "excluded_paths": [".github/workflows/**"],
            "strategy": "three-way-path-and-content-merge"
        }
        (self.root / ".github" / "upstream-baseline.json").write_text(
            json.dumps(config), encoding="utf-8"
        )
        return upstream

    def run_engine(self, mode):
        report = self.root / "report.json"
        env = os.environ.copy()
        env.pop("GITHUB_STEP_SUMMARY", None)
        subprocess.run(
            ["python3", str(self.root / "scripts" / "upstream_sync.py"),
             "--mode", mode, "--report", str(report)],
            cwd=self.root, env=env, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        return json.loads(report.read_text(encoding="utf-8"))

    def test_clean_three_way_merge_and_upstream_deletion(self):
        def local_edit(test):
            test.write("shared.txt", "LOCAL-alpha\nbase-middle\nomega\n")
            test.write("local-only.txt", "keep me\n")

        def upstream_edit(test):
            test.write("shared.txt", "alpha\nbase-middle\nUPSTREAM-omega\n")
            (test.root / "remove-me.txt").unlink()
            test.write("upstream-added.txt", "new upstream file\n")

        upstream = self.prepare_refs(local_edit, upstream_edit)
        report = self.run_engine("dry-run")
        self.assertEqual(report["status"], "changes")
        self.assertEqual(report["conflicts"], [])
        self.assertIn("shared.txt", report["changed_files"])
        self.assertFalse((self.root / "upstream-added.txt").exists())

        report = self.run_engine("apply")
        self.assertEqual(report["status"], "changes")
        self.assertTrue(report["baseline_advanced"])
        self.assertEqual(
            (self.root / "shared.txt").read_text(encoding="utf-8"),
            "LOCAL-alpha\nbase-middle\nUPSTREAM-omega\n"
        )
        self.assertTrue((self.root / "upstream-added.txt").exists())
        self.assertFalse((self.root / "remove-me.txt").exists())
        self.assertEqual(
            (self.root / "local-only.txt").read_text(encoding="utf-8"),
            "keep me\n"
        )
        config = json.loads((self.root / ".github" / "upstream-baseline.json").read_text())
        self.assertEqual(config["baseline_commit"], upstream)

    def test_overlapping_edits_abort_transactionally(self):
        def local_edit(test):
            test.write("shared.txt", "LOCAL replacement\n")

        def upstream_edit(test):
            test.write("shared.txt", "UPSTREAM replacement\n")

        self.prepare_refs(local_edit, upstream_edit)
        before = (self.root / "shared.txt").read_text(encoding="utf-8")
        report = self.run_engine("apply")
        self.assertEqual(report["status"], "conflict")
        self.assertEqual(report["conflicts"], ["shared.txt"])
        self.assertEqual((self.root / "shared.txt").read_text(encoding="utf-8"), before)
        config = json.loads((self.root / ".github" / "upstream-baseline.json").read_text())
        self.assertEqual(config["baseline_commit"], self.baseline)

    def test_local_deletion_is_preserved_when_upstream_is_unchanged(self):
        def local_edit(test):
            (test.root / "remove-me.txt").unlink()

        def upstream_edit(test):
            test.write("upstream-added.txt", "unrelated upstream file\n")

        self.prepare_refs(local_edit, upstream_edit)
        report = self.run_engine("dry-run")
        self.assertEqual(report["status"], "changes")
        self.assertNotIn("remove-me.txt", report["changed_files"])
        self.assertFalse((self.root / "remove-me.txt").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
