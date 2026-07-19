"""Tests for pkg_from_command — extracting a package name from an install command."""

import unittest

from tuistore.installed import (
    pkg_from_command, _heal_pkg, uninstall_command, update_command,
)


class PkgFromCommandVcsUrlTest(unittest.TestCase):
    """VCS URLs (git+https, ssh, plain https) should resolve to the repo name."""

    def test_git_plus_https(self):
        pkg = pkg_from_command("uv", "uv tool install git+https://github.com/Gheat1/ricekit")
        self.assertEqual(pkg, "ricekit")

    def test_git_plus_https_with_dotgit(self):
        pkg = pkg_from_command("pipx", "pipx install git+https://github.com/owner/tool.git")
        self.assertEqual(pkg, "tool")

    def test_plain_https(self):
        pkg = pkg_from_command("uv", "uv tool install https://github.com/owner/myapp")
        self.assertEqual(pkg, "myapp")

    def test_ssh_url(self):
        pkg = pkg_from_command("pipx", "pipx install ssh://git@github.com/owner/thing")
        self.assertEqual(pkg, "thing")

    def test_trailing_slash(self):
        pkg = pkg_from_command("uv", "uv tool install git+https://github.com/owner/repo/")
        self.assertEqual(pkg, "repo")


class PkgFromCommandPlainTest(unittest.TestCase):
    """Non-URL commands should still work as before."""

    def test_simple_uv(self):
        self.assertEqual(pkg_from_command("uv", "uv tool install ruff"), "ruff")

    def test_simple_brew(self):
        self.assertEqual(pkg_from_command("brew", "brew install bat"), "bat")

    def test_brew_tap_formula(self):
        self.assertEqual(pkg_from_command("brew", "brew install user/tap/formula"), "formula")

    def test_cargo(self):
        self.assertEqual(pkg_from_command("cargo", "cargo install ripgrep"), "ripgrep")

    def test_script_returns_none(self):
        self.assertIsNone(pkg_from_command("script", "curl -sSf https://example.com | sh"))


class HealPkgTest(unittest.TestCase):
    """_heal_pkg re-derives a clean package name from stale ledger records."""

    def test_clean_pkg_passed_through(self):
        rec = {"kind": "uv", "command": "uv tool install ruff", "pkg": "ruff"}
        self.assertEqual(_heal_pkg(rec), "ruff")

    def test_git_url_healed(self):
        rec = {"kind": "uv",
               "command": "uv tool install git+https://github.com/Gheat1/ricekit",
               "pkg": "git+https://github.com/Gheat1/ricekit"}
        self.assertEqual(_heal_pkg(rec), "ricekit")

    def test_https_url_healed(self):
        rec = {"kind": "pipx",
               "command": "pipx install https://github.com/owner/tool",
               "pkg": "https://github.com/owner/tool"}
        self.assertEqual(_heal_pkg(rec), "tool")

    def test_empty_pkg_rederived(self):
        rec = {"kind": "brew", "command": "brew install bat", "pkg": ""}
        self.assertEqual(_heal_pkg(rec), "bat")


class StaleLedgerCommandTest(unittest.TestCase):
    """uninstall/update commands work even with old URL-valued ledger entries."""

    def test_uninstall_with_stale_url_pkg(self):
        rec = {"kind": "uv",
               "command": "uv tool install git+https://github.com/Gheat1/ricekit",
               "pkg": "git+https://github.com/Gheat1/ricekit",
               "bin": "git+https://github.com/Gheat1/ricekit"}
        cmd = uninstall_command(rec)
        self.assertEqual(cmd, "uv tool uninstall ricekit")

    def test_update_with_stale_url_pkg(self):
        rec = {"kind": "uv",
               "command": "uv tool install git+https://github.com/Gheat1/ricekit",
               "pkg": "git+https://github.com/Gheat1/ricekit"}
        cmd = update_command(rec)
        self.assertEqual(cmd, "uv tool upgrade ricekit")

    def test_uninstall_with_clean_pkg(self):
        rec = {"kind": "brew", "command": "brew install bat",
               "pkg": "bat", "bin": "bat"}
        self.assertEqual(uninstall_command(rec), "brew uninstall bat")


if __name__ == "__main__":
    unittest.main()
