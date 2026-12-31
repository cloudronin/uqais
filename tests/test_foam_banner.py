import tempfile
import unittest
from pathlib import Path

from uqais import solvers


class FoamBannerTest(unittest.TestCase):
    def test_banner_and_failures(self):
        cfg = dict(output="value.dat", scalar="areaAverage(p)")
        banner = "trapFpe: Floating point exception trapping enabled (FOAM_SIGFPE).\n"
        log = banner * 2 + "Time = 40\nSIMPLE solution converged in 40 iterations\nEnd\n"
        data = "# Time areaAverage(p)\n40 2.5\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "postProcessing" / cfg["output"]
            target.parent.mkdir()
            target.write_text(data)
            self.assertEqual(solvers._foam(root, cfg, log), 2.5)
            for bad in [
                log + "#0 Foam::sigFpe::sigHandler(int)\nFloating point exception (core dumped)\n",
                log + "FOAM FATAL ERROR: solver failed\n",
                log.replace("enabled", "disabled"),
                log.replace("converged", "stopped"),
                log.replace("End", ""),
                log + "Time = 41\n",
            ]:
                with self.subTest(log=bad), self.assertRaises(ValueError):
                    solvers._foam(root, cfg, bad)
            for bad in [data.replace("40", "39"), data.replace("areaAverage(p)", "other")]:
                target.write_text(bad)
                with self.subTest(data=bad), self.assertRaises(ValueError):
                    solvers._foam(root, cfg, log)
