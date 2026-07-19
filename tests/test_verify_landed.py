"""Tests for verify_landed — the post-install verification check."""

import unittest
from unittest.mock import patch, MagicMock

from tuistore.installer import make
from tuistore.installed import verify_landed, candidate_bins


class CandidateBinsTest(unittest.TestCase):
    def test_name_always_included(self):
        methods = [make("uv", "uv tool install ricekit")]
        cands = candidate_bins("ricekit", methods)
        self.assertIn("ricekit", cands)

    def test_pkg_from_command_included(self):
        methods = [make("cargo", "cargo install bat")]
        cands = candidate_bins("bat", methods)
        self.assertIn("bat", cands)

    def test_short_names_excluded(self):
        """Candidate names shorter than 2 chars are filtered out."""
        methods = [make("brew", "brew install a")]
        cands = candidate_bins("a", methods)
        self.assertEqual(cands, set())


class VerifyLandedPathOnlyTest(unittest.TestCase):
    """verify_landed finds the binary on PATH — no fallback needed."""

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ricekit", "ls"}))
    def test_binary_on_path(self, _bins):
        methods = [make("uv", "uv tool install ricekit")]
        self.assertTrue(verify_landed("ricekit", methods))

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"bat", "ls"}))
    def test_cargo_binary_on_path(self, _bins):
        methods = [make("cargo", "cargo install bat")]
        self.assertTrue(verify_landed("bat", methods, kind="cargo",
                                      command="cargo install bat"))


class VerifyLandedManagerFallbackTest(unittest.TestCase):
    """Binary name doesn't match the PATH scan — fall back to the manager."""

    @patch("tuistore.installed.path_binaries",
           return_value=frozenset({"ricekit-gallery", "ls"}))
    def test_uv_fallback_by_name(self, _bins):
        """ricekit installs ricekit-gallery (not ricekit), so the PATH scan
        for 'ricekit' misses.  The uv fallback finds it."""
        methods = [make("uv", "uv tool install git+https://github.com/Gheat1/ricekit")]
        fake_uv = MagicMock(return_value={"ricekit"})
        with patch.dict("tuistore.installed._MANAGER_QUERY", {"uv": fake_uv}):
            self.assertTrue(verify_landed(
                "ricekit", methods, kind="uv",
                command="uv tool install git+https://github.com/Gheat1/ricekit"))
        fake_uv.assert_called_once()

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"btm", "ls"}))
    def test_brew_fallback_by_pkg(self, _bins):
        """bottom installs btm — PATH has btm but candidate_bins looks for
        'bottom'. brew reports 'bottom' as installed."""
        methods = [make("brew", "brew install bottom")]
        fake_brew = MagicMock(return_value={"bottom"})
        with patch.dict("tuistore.installed._MANAGER_QUERY", {"brew": fake_brew}):
            self.assertTrue(verify_landed("bottom", methods, kind="brew",
                                          command="brew install bottom"))

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ls"}))
    def test_cargo_binstall_uses_cargo_query(self, _bins):
        """cargo-binstall shares cargo's installed list."""
        methods = [make("cargo-binstall", "cargo binstall lsd")]
        fake_cargo = MagicMock(return_value={"lsd"})
        with patch.dict("tuistore.installed._MANAGER_QUERY",
                        {"cargo-binstall": fake_cargo}):
            self.assertTrue(verify_landed("lsd", methods, kind="cargo-binstall",
                                          command="cargo binstall lsd"))
        fake_cargo.assert_called_once()


class VerifyLandedNoMatchTest(unittest.TestCase):
    """Neither PATH nor manager fallback finds the tool."""

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ls"}))
    def test_not_found_anywhere(self, _bins):
        methods = [make("uv", "uv tool install ghost")]
        fake_uv = MagicMock(return_value=set())
        with patch.dict("tuistore.installed._MANAGER_QUERY", {"uv": fake_uv}):
            self.assertFalse(verify_landed("ghost", methods, kind="uv",
                                           command="uv tool install ghost"))

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ls"}))
    def test_unknown_kind_no_fallback(self, _bins):
        """An unknown manager kind can't be queried — returns False."""
        methods = [make("script", "curl -sSf https://example.com | sh")]
        self.assertFalse(verify_landed("ghost", methods, kind="script",
                                       command="curl -sSf https://example.com | sh"))


class VerifyLandedBackwardCompatTest(unittest.TestCase):
    """Calling without kind/command (old API) still works."""

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ricekit", "ls"}))
    def test_no_kind_path_hit(self, _bins):
        methods = [make("uv", "uv tool install ricekit")]
        self.assertTrue(verify_landed("ricekit", methods))

    @patch("tuistore.installed.path_binaries", return_value=frozenset({"ls"}))
    def test_no_kind_path_miss(self, _bins):
        """Without kind, no fallback is attempted — same as old behavior."""
        methods = [make("uv", "uv tool install ricekit")]
        self.assertFalse(verify_landed("ricekit", methods))


if __name__ == "__main__":
    unittest.main()
