"""Unit tests for the core blueprint pipeline (Grid, palettes, validator, BOM, renderer)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from blueprints.casa_pre_hardmode import build_casa_pre_hardmode
from src.bom import compute_bom
from src.grid import Grid
from src.palettes import validate_palette_stage
from src.primitives import build_room, place_door, place_multi_tile
from src.renderer import render_preview
from src.validator import validate_grid


class TestPipelineCore(unittest.TestCase):
    def test_casa_pre_hardmode_passes_validation(self) -> None:
        grid = build_casa_pre_hardmode()
        report = validate_grid(grid)
        self.assertTrue(report.ok, msg=report.summary())

    def test_palette_stage_blocks_hardmode_in_pre_boss(self) -> None:
        grid = Grid(10, 10, stage="pre_boss")
        grid.set_tile(2, 2, "crystal_block")
        errors = validate_palette_stage(grid)
        self.assertTrue(len(errors) > 0)

    def test_validator_catches_missing_light_and_furniture(self) -> None:
        grid = Grid(16, 12, stage="pre_boss")
        build_room(grid, 2, 2, 12, 8, border_tile="wood", wall="wood_wall", name="Vazio")
        report = validate_grid(grid)
        codes = {e.code for e in report.errors}
        self.assertIn("ROOM_NO_LIGHT", codes)
        self.assertIn("ROOM_NO_SURFACE", codes)
        self.assertIn("ROOM_NO_COMFORT", codes)
        self.assertIn("ROOM_NO_ENTRANCE", codes)

    def test_validator_catches_open_background_wall(self) -> None:
        grid = Grid(16, 12, stage="pre_boss")
        build_room(grid, 2, 2, 12, 8, border_tile="wood", wall="wood_wall", name="Furada")
        grid.set_wall(5, 5, None)
        place_door(grid, 2, 9, "wooden_door")
        place_multi_tile(grid, 5, 9, "wooden_table")
        place_multi_tile(grid, 9, 9, "wooden_chair")
        grid.set_tile(4, 4, "torch")
        report = validate_grid(grid)
        codes = {e.code for e in report.errors}
        self.assertIn("ROOM_OPEN_WALL", codes)

    def test_validator_catches_floating_furniture(self) -> None:
        grid = Grid(12, 12, stage="pre_boss")
        place_multi_tile(grid, 3, 6, "wooden_table")  # no floor below row 5
        report = validate_grid(grid)
        codes = {e.code for e in report.errors}
        self.assertIn("FLOATING_FURNITURE", codes)

    def test_bom_normalizes_multi_tile_items(self) -> None:
        grid = Grid(14, 12, stage="pre_boss")
        build_room(grid, 1, 1, 12, 8, border_tile="wood", wall="wood_wall")
        place_door(grid, 1, 8, "wooden_door")
        place_multi_tile(grid, 4, 8, "wooden_table")
        place_multi_tile(grid, 8, 8, "wooden_chair")
        bom = {e.key: e.count for e in compute_bom(grid)}
        self.assertEqual(bom.get("wooden_door"), 1)
        self.assertEqual(bom.get("wooden_table"), 1)
        self.assertEqual(bom.get("wooden_chair"), 1)

    def test_renderer_outputs_png(self) -> None:
        grid = build_casa_pre_hardmode()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "preview.png"
            render_preview(grid, out, cell_size=12)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()
