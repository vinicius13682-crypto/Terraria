"""Round-trip test for ``samples/calibracao.twpack`` (Phase 1)."""

from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from src.twpack_codec import DEFAULT_CALIBRATION_PATH, inspect_twpack, load_twpack, save_twpack


class TestTwpackRoundtrip(unittest.TestCase):
    def test_roundtrip_calibration_sample_exact_bytes(self) -> None:
        if not DEFAULT_CALIBRATION_PATH.exists():
            self.skipTest(
                f"Arquivo de calibração ausente em '{DEFAULT_CALIBRATION_PATH}'."
            )
        info = inspect_twpack(DEFAULT_CALIBRATION_PATH)
        self.assertEqual(info["format"], "zip")

        grid = load_twpack(DEFAULT_CALIBRATION_PATH)
        self.assertEqual((grid.width, grid.height), (16, 16))

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "roundtrip.twpack"
            save_twpack(grid, out)

            with zipfile.ZipFile(DEFAULT_CALIBRATION_PATH, "r") as orig, zipfile.ZipFile(
                out, "r"
            ) as rt:
                self.assertEqual(sorted(orig.namelist()), sorted(rt.namelist()))
                for entry in orig.namelist():
                    self.assertEqual(
                        orig.read(entry),
                        rt.read(entry),
                        msg=f"Divergência byte-a-byte em '{entry}' no round-trip!",
                    )

            reloaded = load_twpack(out)
            self.assertEqual((grid.width, grid.height), (reloaded.width, reloaded.height))


if __name__ == "__main__":
    unittest.main()
