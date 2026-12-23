"""Offline checks. No real notifications, network requests or desktop changes."""
from pathlib import Path
import os
import runpy
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "config/waybar/scripts"


class ClockTests(unittest.TestCase):
    def test_due_timer_fires_once_and_preserves_alarm(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, XDG_RUNTIME_DIR=root):
            update = runpy.run_path(str(SCRIPTS / "clock-tools.py"))["update"]
            with patch("subprocess.Popen") as launch, patch("time.clock_gettime", return_value=100) as tick:
                update("alarm", [7, 30])
                update("timer", 3)
                tick.return_value = 102
                self.assertIn("timer", update(poll=True)[0])
                launch.assert_not_called()
                tick.return_value = 103
                self.assertEqual(set(update(poll=True)[0]), {"alarm"})
                update(poll=True)
                self.assertEqual([call.args[0][0] for call in launch.call_args_list],
                                 ["pw-play", "notify-send"])


class SpeedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = runpy.run_path(str(SCRIPTS / "speed_test.py"), run_name="speed_test")

    def test_budget_includes_warmup(self):
        job = self.module["SpeedTest"]()
        totals = [0, 0]

        def transfer(upload, size, progress):
            totals[int(upload)] += size
            progress(size)

        job.transfer = transfer
        result = job.run(lambda *_: None)
        self.assertEqual(totals, [64_000_000, 64_000_000])
        self.assertEqual(set(result), {"download", "upload"})

    def test_cancel_during_download_skips_upload(self):
        job = self.module["SpeedTest"]()
        directions = []

        def transfer(upload, size, progress):
            job.check()
            directions.append(upload)
            if len(directions) == 2:
                job.cancel()

        job.transfer = transfer
        with self.assertRaises(self.module["Cancelled"]):
            job.run(lambda *_: None)
        self.assertEqual(directions, [False, False])

    def test_cancel_before_start(self):
        job = self.module["SpeedTest"]()
        job.cancel()
        with patch.object(job.conn, "request") as request:
            with self.assertRaises(self.module["Cancelled"]):
                job.run(lambda *_: None)
            request.assert_not_called()


if __name__ == "__main__":
    unittest.main()
