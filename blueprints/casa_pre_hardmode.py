"""Pre-Hardmode starter house blueprint using the core pipeline.

Layout (32 x 29 tiles):
- Foundation skirt: 6 tiles deep below ground floor (gray brick + stone core).
- Ground floor (2 rooms):
  - Left room (NPC 1): 12x8 with door, window, table, chair, torch.
  - Right room (Crafting/Entry): 14x8 with door, window, work bench, chair,
    furnace, anvil, torches, and platform stairs leading to the second floor.
- Second floor (NPC 2): 16x7 above the main structure with window, table,
  chair, torches, and pitched sloped red brick roof.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly via `python3 blueprints/casa_pre_hardmode.py`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.bom import write_bom_markdown
from src.grid import Grid
from src.primitives import (
    build_foundation_skirt,
    build_platform_stairs,
    build_room,
    build_sloped_roof,
    place_door,
    place_multi_tile,
    place_spaced_torches,
    place_window,
)
from src.renderer import render_preview
from src.twpack_codec import export_grid_debug_json, save_twpack
from src.validator import validate_grid


def build_casa_pre_hardmode() -> Grid:
    grid = Grid(width=32, height=29, name="casa_pre_hardmode", stage="pre_hardmode")

    base_x = 3
    total_w = 25
    ground_floor_y = 21  # Solid floor row of the ground floor (skirt occupies 22..27)

    # 1. Foundation skirt (6 blocks deep)
    build_foundation_skirt(
        grid,
        base_x,
        ground_floor_y,
        total_w,
        depth=6,
        outer_tile="gray_brick",
        fill_wall="stone_wall",
        fill_core_tile="stone",
    )

    # 2. Ground floor rooms (share interior dividing wall at x=14)
    # Left NPC room: x=3..14 (width 12), y=14..21 (height 8)
    build_room(
        grid,
        x=3,
        y=14,
        width=12,
        height=8,
        border_tile="wood",
        floor_tile="gray_brick",
        ceiling_tile="wood",
        wall="wood_wall",
        name="Quarto Guia (Térreo)",
    )
    # Right crafting/entry room: x=14..27 (width 14), y=14..21 (height 8)
    build_room(
        grid,
        x=14,
        y=14,
        width=14,
        height=8,
        border_tile="wood",
        floor_tile="gray_brick",
        ceiling_tile="wood",
        wall="plank_wall",
        name="Oficina (Térreo)",
    )

    # 3. Second floor NPC room: x=7..23 (width 17), y=8..14 (height 7)
    build_room(
        grid,
        x=7,
        y=8,
        width=17,
        height=7,
        border_tile="wood",
        floor_tile="wood",
        ceiling_tile="wood",
        wall="wood_wall",
        name="Quarto Superior",
    )

    # 4. Pitched sloped roof above second floor (classic pointed gable)
    build_sloped_roof(
        grid,
        x=7,
        y_base=8,
        width=17,
        tile="red_brick",
        wall="plank_wall",
        overhang=1,
        thickness=1,
        peak_height=8,
    )
    # Clean exterior side eaves strictly outside the second-floor walls (x=7 and x=23)
    from src.grid import SLOPE_DOWN_LEFT, SLOPE_DOWN_RIGHT
    for ex in (4, 5, 6):
        grid.set_tile(ex, 13, "red_brick", slope=0)
    grid.set_tile(3, 13, "red_brick", slope=SLOPE_DOWN_LEFT)
    for ex in (24, 25, 26):
        grid.set_tile(ex, 13, "red_brick", slope=0)
    grid.set_tile(27, 13, "red_brick", slope=SLOPE_DOWN_RIGHT)

    # 5. Doors (exterior left, interior divider, exterior right)
    place_door(grid, 3, ground_floor_y, "wooden_door")
    place_door(grid, 14, ground_floor_y, "wooden_door")
    place_door(grid, 27, ground_floor_y, "wooden_door")

    # 6. Platform stairs connecting ground floor right room to second floor
    # Floor opening at y=14, x=19..21 (3 wide for generous 2x3 passage)
    for px in (18, 19, 20, 21):
        grid.set_tile(px, 14, "wood_platform")
    build_platform_stairs(
        grid,
        x_start=23,
        y_start=19,
        height=6,
        direction="left",
        platform_tile="wood_platform",
        opening_width=3,
    )

    # 7. Windows
    place_window(grid, 6, 16, 4, 3, "glass_wall")
    place_window(grid, 17, 16, 3, 2, "glass_wall")
    place_window(grid, 11, 10, 5, 2, "glass_wall")

    # 8. Furniture (resting on solid floors)
    # Left NPC room
    place_multi_tile(grid, 6, ground_floor_y, "wooden_table")
    place_multi_tile(grid, 10, ground_floor_y, "wooden_chair")

    # Right crafting room
    place_multi_tile(grid, 16, ground_floor_y, "work_bench")
    place_multi_tile(grid, 18, ground_floor_y, "wooden_chair")
    place_multi_tile(grid, 20, ground_floor_y, "furnace")
    place_multi_tile(grid, 24, ground_floor_y, "iron_anvil")

    # Second floor NPC room
    place_multi_tile(grid, 10, 14, "wooden_table")
    place_multi_tile(grid, 14, 14, "wooden_chair")

    # 9. Lighting (spaced torches with background wall support)
    place_spaced_torches(grid, 5, 12, 16, spacing=7)
    place_spaced_torches(grid, 16, 25, 16, spacing=9)
    place_spaced_torches(grid, 9, 21, 10, spacing=12)

    # 10. Player 2x3 reference silhouettes
    grid.add_player_marker(4, ground_floor_y - 1)   # inside left doorway
    grid.add_player_marker(15, ground_floor_y - 1)  # inside divider doorway
    grid.add_player_marker(16, 13)                  # upper room floor

    return grid


def run_pipeline() -> None:
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = build_casa_pre_hardmode()
    report = validate_grid(grid)
    print(report.summary())

    preview_path = render_preview(grid, out_dir / "casa_pre_hardmode_preview.png", cell_size=18)
    bom_path = write_bom_markdown(grid, out_dir / "casa_pre_hardmode_bom.md")
    json_path = export_grid_debug_json(grid, out_dir / "casa_pre_hardmode_debug.json")

    print(f"Preview: {preview_path}")
    print(f"BOM:     {bom_path}")
    print(f"Debug:   {json_path}")

    if not report.ok:
        sys.exit(1)

    twpack_path = save_twpack(
        grid,
        out_dir / "casa_pre_hardmode.twpack",
        description="Casa inicial Pre-Hardmode com 2 andares, oficina, telhado inclinado e fundacao de 6 blocos.",
    )
    print(f"TWPack:  {twpack_path}")


if __name__ == "__main__":
    run_pipeline()
