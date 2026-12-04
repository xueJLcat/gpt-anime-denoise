"""Regression tests for profile selection. Run with python -m unittest discover -s tests."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import manage_env as manager


class ManagerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        paths = patch.object(manager, "ENVIRONMENTS", Path(temp.name))
        paths.start()
        self.addCleanup(paths.stop)

    def make_env(self, kind):
        python = manager.interpreter(kind)
        python.parent.mkdir(parents=True)
        python.touch()

    def test_status_checks_only_requested_device(self):
        self.make_env("cpu")
        with patch.object(manager, "run_app", return_value=0) as run:
            self.assertEqual(manager.status("cpu"), 0)
            run.assert_called_once_with("cpu", "--check-env")
            self.assertEqual(manager.status("xpu"), 1)

    def test_status_reports_broken_and_busy(self):
        self.make_env("xpu")
        with patch.object(manager, "run_app", return_value=2):
            self.assertEqual(manager.status(), 1)
        with manager.exclusive("xpu"):
            self.assertEqual(manager.status("xpu"), 1)

    def test_existing_environment_starts_once_without_install(self):
        for kind in manager.DEVICES:
            with self.subTest(kind=kind):
                self.make_env(kind)
                with patch.object(manager.setup, "install") as install, patch.object(manager, "run_app", return_value=0) as run:
                    self.assertEqual(manager.execute("start", kind, True), 0)
                    run.assert_called_once_with(kind, "--no-browser")
                    install.assert_not_called()

    def test_new_gpu_profile_has_own_install_target_and_no_cpu_fallback(self):
        with patch.object(manager.setup, "install") as install, patch.object(manager, "run_app", return_value=1):
            self.assertEqual(manager.execute("install", "xpu"), 1)
            install.assert_called_once_with("xpu", {}, allow_cpu_fallback=False, venv=manager.ENVIRONMENTS / "xpu")

    def test_invalid_confirmation_cancels_download(self):
        with patch("builtins.input", side_effect=["?", "1", "typo", "0"]), patch.object(manager, "execute") as execute:
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(manager.menu(), 0)
            self.assertIn("无效选项", output.getvalue())
            self.assertIn("已取消", output.getvalue())
            execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
