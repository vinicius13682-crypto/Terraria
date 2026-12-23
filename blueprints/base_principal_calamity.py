"""Main base blueprint for a full Calamity Mod playthrough (100% vanilla pre_hardmode).

Design: Medieval Forest Manor / Fortress (82 x 50 tiles)
- Subsolo / Porão Técnico (y=36..45):
  - Wide vault space reserved for Magic Storage (Heart + Units) or chest rows.
  - Centered 4-tile Hellevator shaft (x=39..42) capped with platforms.
  - Deep gray brick / stone foundation skirt anchoring onto uneven terrain.
- Térreo — Coração Operacional (y=26..36, double-height):
  - Left Wing (x=6..27): Greenhouse & Alchemy (full-height glass window, table, chair).
  - Center Hall (x=27..54): Crafting & Upgrades (work bench, furnace, anvil + expansion space).
  - Right Wing (x=54..75): Main Entrance & Boss Trophy Hall.
- 2º Andar — Ala Residencial (y=18..26):
  - 4 valid NPC rooms (2 left, 2 right) connected by a central gallery overlooking the hall.
  - Pitched red-brick wing roofs flanking the central tower.
- 3º Andar — Torre do Pylon & Observatório (y=10..18):
  - High pitched gable roof (red brick) with chimney and wide eaves.
  - Open panoramic arch for the Forest Pylon + sky terrace exits.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.bom import write_bom_markdown
from src.grid import SLOPE_DOWN_LEFT, SLOPE_DOWN_RIGHT, SLOPE_NONE, Grid
from src.primitives import (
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


def _fill_dado_walls(grid: Grid, x: int, y_top: int, y_bottom: int, width: int, lower_wall: str, upper_wall: str, split_rows: int = 2) -> None:
    """Apply decorative lower wainscoting (dado) + upper background wall."""
    for y in range(y_top, y_bottom + 1):
        wall = lower_wall if y >= y_bottom - split_rows + 1 else upper_wall
        for dx in range(width):
            grid.set_wall(x + dx, y, wall)


def _place_floor_platform_opening(grid: Grid, x_start: int, width: int, y: int) -> None:
    for dx in range(width):
        grid.set_tile(x_start + dx, y, "wood_platform")


def build_base_principal() -> Grid:
    grid = Grid(width=82, height=50, name="base_principal_calamity", stage="pre_hardmode")

    # Key horizontal bounds (symmetric around x=40..41)
    left_x = 6
    right_x = 75
    ground_y = 36
    floor2_y = 26
    floor3_y = 18
    tower_top_y = 10

    # ------------------------------------------------------------------
    # 1. SUBSOLO / PORÃO (Magic Storage Vault + Centered Hellevator)
    # ------------------------------------------------------------------
    # Outer deep foundation piers (anchoring skirt)
    for y in range(37, 49):
        for px in (6, 7, 74, 75):
            grid.set_tile(px, y, "gray_brick")
            grid.set_wall(px, y, "stone_wall")
        # Slight stepped stone skirt on far edges
        if y <= 45:
            grid.set_wall(8, y, "stone_wall")
            grid.set_wall(9, y, "gray_brick_wall")
            grid.set_wall(72, y, "gray_brick_wall")
            grid.set_wall(73, y, "stone_wall")

    # Main underground vault (x=10..71, y=36..44)
    grid.clear_rect(11, 37, 60, 7, walls=False)
    for y in range(37, 44):
        for x in range(10, 72):
            # Subtle stone slab + gray brick vault wall pattern
            wall = "stone_slab_wall" if (x % 8 in (0, 1)) else "gray_brick_wall"
            grid.set_wall(x, y, wall)
    # Vault outer side walls
    for y in range(37, 45):
        grid.set_tile(10, y, "gray_brick")
        grid.set_tile(11, y, "gray_brick")
        grid.set_tile(70, y, "gray_brick")
        grid.set_tile(71, y, "gray_brick")
    # Vault bottom slab (2 thick) with 4-wide Hellevator opening at x=39..42
    for x in range(6, 76):
        if 39 <= x <= 42:
            grid.set_tile(x, 44, "wood_platform")
            grid.clear_tile(x, 45)
            grid.set_wall(x, 44, "stone_wall")
            grid.set_wall(x, 45, "stone_wall")
        else:
            if 10 <= x <= 71:
                grid.set_tile(x, 44, "gray_brick")
                grid.set_tile(x, 45, "stone")
                grid.set_wall(x, 44, "stone_wall")
                grid.set_wall(x, 45, "stone_wall")
    # Hellevator brick collar extending down to y=48
    for y in range(44, 49):
        for sx in (38, 43):
            grid.set_tile(sx, y, "gray_brick")
            grid.set_wall(sx, y, "stone_wall")
        for sx in range(39, 43):
            grid.set_wall(sx, y, "stone_slab_wall")
    # Decorative recessed arch under outer wings (y=44..48)
    for x in range(8, 12):
        for y in range(44, 47):
            grid.set_tile(x, y, "stone")
            grid.set_wall(x, y, "stone_wall")
    for x in range(70, 74):
        for y in range(44, 47):
            grid.set_tile(x, y, "stone")
            grid.set_wall(x, y, "stone_wall")
    # Side buttress columns under ground floor
    for bx in (18, 27, 54, 63):
        for y in range(37, 44):
            grid.set_wall(bx, y, "stone_wall")
    # Solid pillar supports flanking vault center (around Hellevator)
    for px in (36, 45):
        for y in range(37, 44):
            grid.set_wall(px, y, "stone_slab_wall")

    # Basement lighting
    place_spaced_torches(grid, 14, 34, 39, spacing=10)
    place_spaced_torches(grid, 47, 67, 39, spacing=10)

    # ------------------------------------------------------------------
    # 2. TÉRREO — CORAÇÃO OPERACIONAL (Double-height y=26..36)
    # ------------------------------------------------------------------
    # Left Wing: Greenhouse & Alchemy (x=6..27, w=22, h=11)
    build_room(
        grid, x=6, y=floor2_y, width=22, height=11,
        border_tile="boreal_wood", floor_tile="gray_brick", ceiling_tile="wood",
        wall="plank_wall", name="Estufa & Alquimia",
    )
    _fill_dado_walls(grid, 7, 27, 35, 20, "gray_brick_wall", "plank_wall", split_rows=2)

    # Center Hall: Crafting & Upgrades (x=27..54, w=28, h=11)
    build_room(
        grid, x=27, y=floor2_y, width=28, height=11,
        border_tile="boreal_wood", floor_tile="gray_brick", ceiling_tile="wood",
        wall="stone_slab_wall", name="Salão de Craft",
    )
    _fill_dado_walls(grid, 28, 27, 35, 26, "gray_brick_wall", "plank_wall", split_rows=2)

    # Right Wing: Main Entrance & Trophy Hall (x=54..75, w=22, h=11)
    build_room(
        grid, x=54, y=floor2_y, width=22, height=11,
        border_tile="boreal_wood", floor_tile="gray_brick", ceiling_tile="wood",
        wall="plank_wall", name="Hall de Troféus",
    )
    _fill_dado_walls(grid, 55, 27, 35, 20, "gray_brick_wall", "plank_wall", split_rows=2)

    # ------------------------------------------------------------------
    # 3. 2º ANDAR — ALA RESIDENCIAL (4 NPC Rooms + Central Gallery)
    # ------------------------------------------------------------------
    # Left wing NPC rooms (x=6..30)
    build_room(
        grid, x=6, y=floor3_y, width=13, height=9,
        border_tile="wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Quarto NPC 1",
    )
    _fill_dado_walls(grid, 7, 19, 25, 11, "gray_brick_wall", "wood_wall", split_rows=2)

    build_room(
        grid, x=18, y=floor3_y, width=13, height=9,
        border_tile="wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Quarto NPC 2",
    )
    _fill_dado_walls(grid, 19, 19, 25, 11, "gray_brick_wall", "wood_wall", split_rows=2)

    # Central Gallery (x=30..51, open hall overlooking crafting floor)
    build_room(
        grid, x=30, y=floor3_y, width=22, height=9,
        border_tile="wood", floor_tile="wood", ceiling_tile="wood",
        wall="plank_wall", name="Galeria Central", register_room=False,
    )
    _fill_dado_walls(grid, 31, 19, 25, 20, "gray_brick_wall", "plank_wall", split_rows=2)

    # Right wing NPC rooms (x=51..75)
    build_room(
        grid, x=51, y=floor3_y, width=13, height=9,
        border_tile="wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Quarto NPC 3",
    )
    _fill_dado_walls(grid, 52, 19, 25, 11, "gray_brick_wall", "wood_wall", split_rows=2)

    build_room(
        grid, x=63, y=floor3_y, width=13, height=9,
        border_tile="wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Quarto NPC 4",
    )
    _fill_dado_walls(grid, 64, 19, 25, 11, "gray_brick_wall", "wood_wall", split_rows=2)

    # ------------------------------------------------------------------
    # 4. 3º ANDAR — TORRE DO PYLON & OBSERVATÓRIO (x=30..51, y=10..18)
    # ------------------------------------------------------------------
    build_room(
        grid, x=30, y=tower_top_y, width=22, height=9,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood",
        wall="wood_wall", name="Torre do Pylon",
    )
    _fill_dado_walls(grid, 31, 11, 17, 20, "gray_brick_wall", "wood_wall", split_rows=2)

    # ------------------------------------------------------------------
    # 5. TELHADOS INCLINADOS (Gable Suavizado com Martelo + Asas 1:1)
    # ------------------------------------------------------------------
    # Main tower tall gable roof (peak at y=2)
    build_sloped_roof(
        grid, x=30, y_base=tower_top_y, width=22,
        tile="red_brick", wall="plank_wall", overhang=2, thickness=1, peak_height=8,
    )
    # Smooth ridge shoulder transition with hammered half-blocks + solid red_brick core
    # (eliminates the sharp gap between sloped edge and flat ridge cap)
    grid.set_tile(35, 2, "red_brick", slope=SLOPE_DOWN_LEFT)
    for rx in range(36, 46):
        grid.set_tile(rx, 2, "red_brick", half_block=True)
    grid.set_tile(46, 2, "red_brick", slope=SLOPE_DOWN_RIGHT)
    # Timber eave trim under tower overhangs
    grid.set_tile(29, tower_top_y, "boreal_wood")
    grid.set_tile(52, tower_top_y, "boreal_wood")
    # Small cozy glass attic window inside the tower roof
    place_window(grid, 39, 5, 4, 2, "glass_wall")

    # Smooth 1:1 hammered left wing roof (rising cleanly from x=4,y=17 to x=8,y=13, then flat to tower x=29)
    for i in range(4):
        row_y = 17 - i
        lx = 4 + i
        grid.set_tile(lx, row_y, "red_brick", slope=SLOPE_DOWN_LEFT)
        if lx + 1 <= 29:
            grid.set_tile(lx + 1, row_y, "boreal_wood", slope=SLOPE_NONE)
        for fill_x in range(lx + 2, 30):
            grid.set_wall(fill_x, row_y, "plank_wall")
    # Flat wing ridge with smooth hammered half-block transition into the 1:1 slope
    for rx in range(8, 30):
        grid.set_tile(rx, 14, "red_brick", slope=SLOPE_NONE)
        if rx < 29:
            grid.set_tile(rx, 13, "red_brick", half_block=True)
    grid.set_tile(29, 13, "red_brick", slope=SLOPE_NONE)

    # Smooth 1:1 hammered right wing roof (mirrors left wing from x=77,y=17 up to x=73,y=13)
    for i in range(4):
        row_y = 17 - i
        rx = 77 - i
        grid.set_tile(rx, row_y, "red_brick", slope=SLOPE_DOWN_RIGHT)
        if rx - 1 >= 52:
            grid.set_tile(rx - 1, row_y, "boreal_wood", slope=SLOPE_NONE)
        for fill_x in range(52, rx - 1):
            grid.set_wall(fill_x, row_y, "plank_wall")
    for rx in range(52, 74):
        grid.set_tile(rx, 14, "red_brick", slope=SLOPE_NONE)
        if rx > 52:
            grid.set_tile(rx, 13, "red_brick", half_block=True)
    grid.set_tile(52, 13, "red_brick", slope=SLOPE_NONE)

    # Chimney on the right slope of the tower roof
    for cy in range(2, 7):
        grid.set_tile(47, cy, "gray_brick")
        grid.set_tile(48, cy, "gray_brick")
    grid.set_tile(46, 2, "gray_brick", slope=SLOPE_DOWN_LEFT)
    grid.set_tile(49, 2, "gray_brick", slope=SLOPE_DOWN_RIGHT)

    # ------------------------------------------------------------------
    # 6. JANELAS PANORÂMICAS
    # ------------------------------------------------------------------
    # Greenhouse tall glass wall
    place_window(grid, 9, 28, 14, 5, "glass_wall")
    # Center crafting hall twin tall windows
    place_window(grid, 31, 28, 5, 5, "glass_wall")
    place_window(grid, 46, 28, 5, 5, "glass_wall")
    # Trophy hall window
    place_window(grid, 61, 28, 8, 4, "glass_wall")
    # 2nd floor NPC room windows
    for wx in (10, 22, 55, 67):
        place_window(grid, wx, 20, 5, 3, "glass_wall")
    # Central Gallery overlook window
    place_window(grid, 36, 20, 10, 3, "glass_wall")
    # Tower Pylon panoramic window
    place_window(grid, 35, 11, 12, 4, "glass_wall")

    # ------------------------------------------------------------------
    # 7. PORTAS & PASSAGENS (garantindo 2x3 em tudo)
    # ------------------------------------------------------------------
    # Ground floor doors (exterior left, wing dividers, exterior right)
    for dx in (6, 27, 54, 75):
        place_door(grid, dx, ground_y, "wooden_door")

    # 2nd floor doors (connecting all 4 NPC rooms to the central gallery)
    for dx in (18, 30, 51, 63):
        place_door(grid, dx, floor2_y, "wooden_door")

    # Hellevator opening in ground floor center hall (x=39..42) + easy climb steps
    _place_floor_platform_opening(grid, 39, 4, ground_y)
    for py in (39, 42):
        _place_floor_platform_opening(grid, 39, 4, py)

    # Platform stairs: Ground floor (Center Hall) -> 2nd floor (Gallery)
    # Keep solid floor blocks under doors at x=30 and x=51!
    _place_floor_platform_opening(grid, 31, 4, floor2_y)
    build_platform_stairs(grid, x_start=38, y_start=33, height=8, direction="left", platform_tile="wood_platform", opening_width=1)
    _place_floor_platform_opening(grid, 47, 4, floor2_y)
    build_platform_stairs(grid, x_start=43, y_start=33, height=8, direction="right", platform_tile="wood_platform", opening_width=1)
    grid.set_tile(30, floor2_y, "wood")
    grid.set_tile(51, floor2_y, "wood")

    # Platform stairs: 2nd floor (Gallery) -> 3rd floor (Tower Pylon)
    _place_floor_platform_opening(grid, 39, 4, floor3_y)
    build_platform_stairs(grid, x_start=46, y_start=24, height=7, direction="left", platform_tile="wood_platform", opening_width=2)

    # Sky terrace side doors in Tower (exit to boss arenas)
    place_door(grid, 30, floor3_y, "wooden_door")
    place_door(grid, 51, floor3_y, "wooden_door")

    # ------------------------------------------------------------------
    # 8. MOBÍLIA & ESTAÇÕES DE CRAFT
    # ------------------------------------------------------------------
    # Ground floor — Greenhouse & Alchemy
    place_multi_tile(grid, 11, ground_y, "wooden_table")
    place_multi_tile(grid, 15, ground_y, "wooden_chair")
    place_multi_tile(grid, 20, ground_y, "work_bench")

    # Ground floor — Center Crafting Hall (leaves wide space for HM/Calamity upgrades!)
    place_multi_tile(grid, 30, ground_y, "work_bench")
    place_multi_tile(grid, 33, ground_y, "furnace")
    place_multi_tile(grid, 47, ground_y, "iron_anvil")
    place_multi_tile(grid, 50, ground_y, "wooden_chair")

    # Ground floor — Main Entrance & Trophy Hall
    place_multi_tile(grid, 60, ground_y, "wooden_table")
    place_multi_tile(grid, 64, ground_y, "wooden_chair")

    # 2nd floor — 4 NPC Rooms
    npc_furn = [
        (10, 14),  # Quarto 1 (table x=10..12, chair x=14)
        (22, 26),  # Quarto 2
        (55, 59),  # Quarto 3
        (67, 71),  # Quarto 4
    ]
    for tx, cx in npc_furn:
        place_multi_tile(grid, tx, floor2_y, "wooden_table")
        place_multi_tile(grid, cx, floor2_y, "wooden_chair")

    # 3rd floor — Tower Pylon Room
    place_multi_tile(grid, 34, floor3_y, "wooden_table")
    place_multi_tile(grid, 46, floor3_y, "wooden_chair")

    # ------------------------------------------------------------------
    # 9. ILUMINAÇÃO (tochas espaçadas)
    # ------------------------------------------------------------------
    # Ground floor
    place_spaced_torches(grid, 8, 25, 29, spacing=8)
    place_spaced_torches(grid, 29, 52, 29, spacing=7)
    place_spaced_torches(grid, 56, 73, 29, spacing=8)
    # 2nd floor
    for tx in (8, 16, 20, 28, 34, 47, 53, 61, 65, 73):
        if grid.get(tx, 21).tile is None:
            grid.set_tile(tx, 21, "torch")
    # 3rd floor tower
    place_spaced_torches(grid, 32, 49, 13, spacing=8)
    # Basement Hellevator beacon torches
    grid.set_tile(37, 46, "torch")
    grid.set_tile(44, 46, "torch")

    # ------------------------------------------------------------------
    # 10. MARCADORES DE ESCALA PLAYER 2x3
    # ------------------------------------------------------------------
    grid.add_player_marker(40, ground_y - 1)  # Center crafting hall above Hellevator
    grid.add_player_marker(16, floor2_y - 1)  # NPC Room 1
    grid.add_player_marker(40, floor3_y - 1)  # Forest Pylon center spot
    grid.add_player_marker(22, 43)            # Basement Magic Storage vault

    return grid


def run_pipeline() -> None:
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = build_base_principal()
    report = validate_grid(grid)
    print(report.summary())

    preview_path = render_preview(grid, out_dir / "base_principal_calamity_preview.png", cell_size=14)
    bom_path = write_bom_markdown(grid, out_dir / "base_principal_calamity_bom.md")
    json_path = export_grid_debug_json(grid, out_dir / "base_principal_calamity_debug.json")

    print(f"Preview: {preview_path}")
    print(f"BOM:     {bom_path}")
    print(f"Debug:   {json_path}")

    if not report.ok:
        sys.exit(1)

    twpack_path = save_twpack(
        grid,
        out_dir / "base_principal_calamity.twpack",
        description="Base Principal Calamity (82x50): porao Magic Storage + Hellevator, salao de craft, alquimia, trofeus, 4 quartos NPC e torre do Pylon.",
    )
    print(f"TWPack:  {twpack_path}")


if __name__ == "__main__":
    run_pipeline()
