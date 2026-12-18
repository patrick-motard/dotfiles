#!/usr/bin/env python3
"""Exercise the public source exclusions using only synthetic files."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]


class OrcaExclusionsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="chezmoi-orca-test-")
        self.root = Path(self.temp.name)
        self.source = self.root / "source" / "repo"
        self.home = self.root / "home"
        self.source.mkdir(parents=True)
        self.home.mkdir()
        self.config = self.root / "source" / "config.toml"
        self.config.write_text("")
        self.env = os.environ.copy()
        self.env.update({"HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1",
                         "GIT_CONFIG_GLOBAL": os.devnull})
        for name in (".gitignore", ".chezmoiignore"):
            shutil.copyfile(REPO / name, self.source / name)

    def tearDown(self):
        self.temp.cleanup()

    def run_command(self, *args, check=True):
        return subprocess.run(args, cwd=self.source, env=self.env, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=check)

    def chezmoi(self, *args, check=True):
        return self.run_command(
            "chezmoi", "--config", str(self.config), "--source", str(self.source),
            "--destination", str(self.home), "--cache", str(self.root / "source" / "cache"),
            "--persistent-state", str(self.root / "source" / "state"), *args, check=check)

    def fixture(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("synthetic fixture\n")
        return path

    def test_unprotected_chezmoi_add_maps_a_bot_file_into_source(self):
        (self.source / ".chezmoiignore").write_text("")
        bot = self.fixture(self.home / ".orca/bots/tinker/SOUL.md")
        self.chezmoi("add", str(bot))
        self.assertTrue((self.source / "dot_orca/bots/tinker/SOUL.md").is_file())

    def test_explicit_and_recursive_chezmoi_add_exclude_orca(self):
        files = [self.fixture(self.home / p) for p in (
            ".orca/bots/tinker/SOUL.md", ".orca/bots/another/config.json",
            ".orca/bots/another/nested/settings.yml", ".orca/config.json")]
        for target in [*files, self.home / ".orca", self.home / ".orca/bots"]:
            result = self.chezmoi("add", str(target))
            self.assertIn("warning: ignoring", result.stderr)
        result = self.chezmoi("--force", "add", str(files[0]))
        self.assertIn("warning: ignoring", result.stderr)
        unexpected = [p for p in self.source.rglob("*") if p.is_file()
                      and "dot_orca" in p.relative_to(self.source).parts[0]]
        self.assertEqual([], unexpected)
        neighbor = self.fixture(self.home / ".orca-public")
        self.chezmoi("add", str(neighbor))
        self.assertEqual("synthetic fixture\n", (self.source / "dot_orca-public").read_text())

    def test_chezmoi_add_excludes_orca_symlink(self):
        (self.home / ".orca").symlink_to(self.home / "elsewhere")
        self.chezmoi("add", str(self.home / ".orca"))
        self.assertFalse((self.source / "symlink_dot_orca").exists())

    def test_chezmoi_apply_excludes_existing_source(self):
        self.fixture(self.source / "dot_orca/bots/another/SOUL.md")
        self.fixture(self.source / "dot_orca/config.json")
        self.fixture(self.source / "dot_orca-public")
        self.fixture(self.source / "tests/test_fixture.py")
        self.chezmoi("apply")
        self.chezmoi("--force", "apply")
        self.assertFalse((self.home / ".orca").exists())
        self.assertFalse((self.home / "tests").exists())
        self.assertTrue((self.home / ".orca-public").is_file())

    def test_git_staging_excludes_source_variants_and_all_bots(self):
        self.run_command("git", "init", "-q")
        protected = [
            "dot_orca/bots/tinker/SOUL.md", "dot_orca/bots/another/config.json",
            "dot_orca/config.json", "private_dot_orca/bots/another/SOUL.md",
            "symlink_dot_orca", "encrypted_private_dot_orca.age",
            "dot_orca.tmpl", ".orca/bots/another/SOUL.md",
        ]
        for path in protected + ["dot_orca-public", "dot_config/orca-public/config.json"]:
            self.fixture(self.source / path)
        self.run_command("git", "add", "--all")
        staged = set(self.run_command("git", "diff", "--cached", "--name-only").stdout.splitlines())
        self.assertTrue(staged.isdisjoint(protected), staged.intersection(protected))
        self.assertIn("dot_orca-public", staged)
        self.assertIn("dot_config/orca-public/config.json", staged)

    def test_git_force_and_tracked_files_bypass_ignore(self):
        self.run_command("git", "init", "-q")
        target = self.fixture(self.source / "dot_orca/bots/another/SOUL.md")
        relative = str(target.relative_to(self.source))
        self.run_command("git", "add", "-f", relative)
        self.assertIn(relative, self.run_command("git", "diff", "--cached", "--name-only").stdout.splitlines())
        target.write_text("changed synthetic fixture\n")
        self.run_command("git", "add", "--all")
        self.assertEqual("changed synthetic fixture\n",
                         self.run_command("git", "show", ":" + relative).stdout)


if __name__ == "__main__":
    unittest.main()
