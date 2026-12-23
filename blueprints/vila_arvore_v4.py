"""4-House Elevated Treehouse Village V4 with Double-Decker Bridges (136 x 58).

Built directly from the user's PARTE 1/2 + PARTE 2/2 reference layout,
with the central bridge shortened to 6 blocks:
- Left & Right covered gazebo switchback staircases anchored over shallow ponds.
- House 1 (x=18..34, w=17): 2 floors + gambrel attic roof, stone plinth + trunk.
- Bridge 1 (x=35..41, w=7): double-decker wood + wood_fence bridges.
- House 2 (x=42..61, w=20): 2 floors + wide pitched gable, stone plinth + trunk.
- Central Bridge (x=62..67, w=6): SHORTENED double-decker bridge linking both halves.
- House 3 (x=68..93, w=26): Grand Triple-Peak Manor on twin flared trunks +
  stone plinths, Crafting Hall + Magic Storage space + brick Hellevator below.
- Bridge 3 (x=94..100, w=7): double-decker wood + wood_fence bridges.
- House 4 (x=101..117, w=17): 2 floors + gambrel attic roof (mirrors House 1).
- 100% vanilla pre_hardmode materials & validated NPC housing/connectivity.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.bom import write_bom_markdown
from src.grid import (
    SLOPE_DOWN_LEFT,
    SLOPE_DOWN_RIGHT,
    SLOPE_NONE,
    SLOPE_UP_LEFT,
    SLOPE_UP_RIGHT,
    Grid,
)
from src.primitives import (
    build_platform_stairs,
    build_room,
    place_door,
    place_multi_tile,
    place_window,
)
from src.renderer import render_preview
from src.twpack_codec import export_grid_debug_json, save_twpack
from src.validator import validate_grid


def _build_gambrel_roof(
    grid: Grid,
    x_left: int,
    x_right: int,
    y_base: int,
    *,
    roof_tile: str = "stone_slab",
    back_wall: str = "wood_wall",
    overhang: int = 1,
    steep_rows: int = 4,
) -> None:
    """Build a crisp gambrel/mansard-style attic roof (45 deg sides + flat top cap)."""
    lx = x_left - overhang
    rx = x_right + overhang
    for step in range(steep_rows):
        y = y_base - 1 - step
        if y < 0:
            break
        for wx in range(lx + 1, rx):
            grid.set_wall(wx, y, back_wall)
        grid.set_tile(lx, y, roof_tile, slope=SLOPE_DOWN_LEFT)
        grid.set_tile(rx, y, roof_tile, slope=SLOPE_DOWN_RIGHT)
        lx += 1
        rx -= 1
    # Flat upper cap row with smooth hammered shoulders
    cap_y = y_base - 1 - steep_rows
    if cap_y >= 0 and lx <= rx:
        grid.set_tile(lx, cap_y, roof_tile, slope=SLOPE_DOWN_LEFT)
        for cx in range(lx + 1, rx):
            grid.set_tile(cx, cap_y, roof_tile, half_block=True)
        if rx > lx:
            grid.set_tile(rx, cap_y, roof_tile, slope=SLOPE_DOWN_RIGHT)


def _build_pointed_gable(
    grid: Grid,
    x_left: int,
    x_right: int,
    y_base: int,
    *,
    roof_tile: str = "stone_slab",
    back_wall: str = "wood_wall",
    overhang: int = 1,
) -> None:
    """Build a sharp pointed 1:1 A-frame gable roof."""
    lx = x_left - overhang
    rx = x_right + overhang
    row = 0
    while lx <= rx:
        y = y_base - 1 - row
        if y < 0:
            break
        for wx in range(lx + 1, rx):
            if grid.in_bounds(wx, y):
                grid.set_wall(wx, y, back_wall)
        if lx == rx:
            grid.set_tile(lx, y, roof_tile, half_block=True)
            break
        if rx - lx == 1:
            grid.set_tile(lx, y, roof_tile, slope=SLOPE_DOWN_LEFT)
            grid.set_tile(rx, y, roof_tile, slope=SLOPE_DOWN_RIGHT)
            break
        grid.set_tile(lx, y, roof_tile, slope=SLOPE_DOWN_LEFT)
        grid.set_tile(rx, y, roof_tile, slope=SLOPE_DOWN_RIGHT)
        lx += 1
        rx -= 1
        row += 1


def _draw_trunk_on_plinth(
    grid: Grid,
    cx: int,
    y_deck: int,
    y_plinth_top: int,
    *,
    half_w: int = 2,
    plinth_half_w: int = 4,
) -> None:
    """Draw a flared pure-solid Living Wood trunk anchored on a heavy stone plinth."""
    span = max(1, y_plinth_top - y_deck)
    for y in range(y_deck + 1, y_plinth_top):
        t = (y - y_deck) / span
        hw = half_w
        if t < 0.20 or t > 0.78:
            hw += 1
        for dx in range(-hw, hw + 1):
            tx = cx + dx
            if grid.in_bounds(tx, y):
                grid.set_wall(tx, y, None)
                grid.set_tile(tx, y, "living_wood")

    # Heavy stone plinth foundation (3 rows deep)
    for dy in range(3):
        py = y_plinth_top + dy
        if py >= grid.height:
            break
        for dx in range(-plinth_half_w, plinth_half_w + 1):
            tx = cx + dx
            if not grid.in_bounds(tx, py):
                continue
            tile = "stone_slab" if (dy == 0 and abs(dx) < plinth_half_w) else "gray_brick"
            grid.set_tile(tx, py, tile)
            grid.set_wall(tx, py, None)


def _draw_double_bridge(grid: Grid, x_start: int, x_end: int, y_floor1: int, y_floor2: int) -> None:
    """Draw double-decker wood bridges with Wooden Fence guardrails."""
    for y in (y_floor1, y_floor2):
        for x in range(x_start, x_end + 1):
            grid.set_tile(x, y, "wood")
            grid.set_wall(x, y - 1, "wood_fence")


def _draw_solid_branch(grid: Grid, points: list[tuple[int, int]], thickness: int = 1) -> None:
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            bx = round(x0 + (x1 - x0) * s / steps)
            by = round(y0 + (y1 - y0) * s / steps)
            for dy in range(thickness):
                for dx in range(thickness):
                    tx, ty = bx + dx, by + dy
                    if not grid.in_bounds(tx, ty):
                        continue
                    existing = grid.get(tx, ty).tile
                    if existing in (None, "living_leaf", "living_wood"):
                        grid.set_tile(tx, ty, "living_wood")
                        grid.set_wall(tx, ty, None)


def _paint_leaf_blob(grid: Grid, cx: int, cy: int, rx: int, ry: int, *, seed: int = 1) -> None:
    for y in range(max(0, cy - ry), min(grid.height, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(grid.width, cx + rx + 1)):
            dx = (x - cx) / max(1, rx)
            dy = (y - cy) / max(1, ry)
            dist = dx * dx + dy * dy
            wobble = 0.09 * (((x * 17 + y * 13 + seed) % 5) - 2)
            if dist + wobble > 1.0:
                continue
            cell = grid.get(x, y)
            if cell.tile is not None or cell.wall is not None:
                continue
            grid.set_wall(x, y, "living_leaf_wall")
            if dist + wobble > 0.30:
                grid.set_tile(x, y, "living_leaf")


def _draw_hanging_vine(grid: Grid, x: int, y_start: int, length: int) -> None:
    for i in range(length):
        y = y_start + i
        if grid.in_bounds(x, y) and grid.get(x, y).tile is None and grid.get(x, y).wall is None:
            grid.set_wall(x, y, "living_leaf_wall")


def build_vila_arvore_v4() -> Grid:
    grid = Grid(width=136, height=58, name="vila_arvore_v4", stage="pre_hardmode")

    floor1_y = 38  # Bottom floor of all 4 elevated houses
    floor2_y = 30  # Upper floor of all 4 elevated houses
    top_y = 22     # Ceiling / attic base of all 4 elevated houses
    plinth_y = 49  # Top row of the heavy stone plinths
    ground_y = 50  # Base forest floor level

    # ------------------------------------------------------------------
    # 1. FOREST FLOOR WITH SHALLOW POND BASINS + HELLEVATOR SHAFT
    # ------------------------------------------------------------------
    for x in range(grid.width):
        is_left_pond = 4 <= x <= 14
        is_right_pond = 121 <= x <= 131
        is_mid_pond_l = 35 <= x <= 41
        is_mid_pond_r = 94 <= x <= 100
        if is_left_pond or is_right_pond:
            gy = 53
        elif is_mid_pond_l or is_mid_pond_r:
            gy = 52
        else:
            gy = ground_y

        # Centered 4-wide Hellevator tucked between House 3's twin stone plinths!
        if 79 <= x <= 82:
            grid.set_tile(x, ground_y, "wood_platform")
            for y in range(ground_y + 1, grid.height):
                grid.set_wall(x, y, "stone_slab_wall")
            continue

        grid.set_tile(x, gy, "stone" if (is_left_pond or is_right_pond) else "dirt")
        if not (is_left_pond or is_right_pond or is_mid_pond_l or is_mid_pond_r):
            grid.set_wall(x, gy, "living_leaf_wall")
        for y in range(gy + 1, grid.height):
            grid.set_tile(x, y, "stone" if y >= 54 else "dirt")
            grid.set_wall(x, y, "stone_wall")

    # Hellevator brick collar (x=78 and x=83)
    for y in range(ground_y, grid.height):
        grid.set_tile(78, y, "gray_brick")
        grid.set_tile(83, y, "gray_brick")
        grid.set_wall(78, y, "stone_wall")
        grid.set_wall(83, y, "stone_wall")

    # ------------------------------------------------------------------
    # 2. TRUNKS, HEAVY STONE PLINTHS & OUTER WOOD BEAM STILTS
    # ------------------------------------------------------------------
    # House 1 trunk
    _draw_trunk_on_plinth(grid, 26, floor1_y, plinth_y, half_w=2, plinth_half_w=4)
    # House 2 trunk
    _draw_trunk_on_plinth(grid, 51, floor1_y, plinth_y, half_w=2, plinth_half_w=4)
    # House 3 (Grand Manor) twin trunks flanking the Hellevator cleanly!
    _draw_trunk_on_plinth(grid, 73, floor1_y, plinth_y, half_w=2, plinth_half_w=3)
    _draw_trunk_on_plinth(grid, 88, floor1_y, plinth_y, half_w=2, plinth_half_w=3)
    # House 4 trunk
    _draw_trunk_on_plinth(grid, 109, floor1_y, plinth_y, half_w=2, plinth_half_w=4)

    # Outer slender Wooden Beam stilts beneath each house's outer corners
    for sx in (19, 33, 43, 60, 102, 116):
        for y in range(floor1_y + 1, ground_y):
            if grid.get(sx, y).tile is None:
                grid.set_tile(sx, y, "wood_beam")

    # ------------------------------------------------------------------
    # 3. LEFT & RIGHT COVERED GAZEBO STAIRCASES (OVER SHALLOW PONDS)
    # ------------------------------------------------------------------
    # LEFT: lower stair (0,49)->(5,44), gazebo (6..11, 44), upper stair (12,43)->(17,38)?
    # Using exact 1:1 math: ground(0,49)->(5,44), gazebo (6..11, 44), upper (12,43)->(18,37->38)
    for i in range(6):
        sx, sy = i, 49 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_LEFT)
        if grid.in_bounds(sx + 1, sy):
            grid.set_tile(sx + 1, sy, "wood", slope=SLOPE_UP_RIGHT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
    # Gazebo deck
    for px in range(6, 12):
        grid.set_tile(px, 44, "wood")
        grid.set_wall(px, 43, "wood_fence")
    # Gazebo support beams dipping into left pond
    for py in range(45, 53):
        grid.set_tile(6, py, "wood_beam")
        grid.set_tile(11, py, "wood_beam")
    # Gazebo posts & pitched stone_slab roof + lantern
    for py in range(40, 44):
        grid.set_tile(6, py, "wood_beam")
        grid.set_tile(11, py, "wood_beam")
    for cx in range(5, 13):
        grid.set_tile(cx, 39, "stone_slab", half_block=(cx in (5, 12)))
    grid.set_tile(5, 39, "stone_slab", slope=SLOPE_DOWN_LEFT)
    grid.set_tile(12, 39, "stone_slab", slope=SLOPE_DOWN_RIGHT)
    for cx in range(6, 12):
        grid.set_tile(cx, 38, "stone_slab", half_block=True)
    grid.set_wall(8, 40, "wood_wall")
    grid.set_wall(8, 41, "wood_wall")
    grid.set_tile(8, 41, "torch")
    # Upper flight from gazebo (12,43) up-right (/) to House 1 floor 1 deck (17,38)
    for i in range(6):
        sx, sy = 12 + i, 43 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_LEFT)
        if sx + 1 <= 17:
            grid.set_tile(sx + 1, sy, "wood", slope=SLOPE_UP_RIGHT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")

    # RIGHT (exact mirror of LEFT)
    for i in range(6):
        sx, sy = 135 - i, 49 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_RIGHT)
        if grid.in_bounds(sx - 1, sy):
            grid.set_tile(sx - 1, sy, "wood", slope=SLOPE_UP_LEFT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
    for px in range(124, 130):
        grid.set_tile(px, 44, "wood")
        grid.set_wall(px, 43, "wood_fence")
    for py in range(45, 53):
        grid.set_tile(124, py, "wood_beam")
        grid.set_tile(129, py, "wood_beam")
    for py in range(40, 44):
        grid.set_tile(124, py, "wood_beam")
        grid.set_tile(129, py, "wood_beam")
    for cx in range(123, 131):
        grid.set_tile(cx, 39, "stone_slab", half_block=(cx in (123, 130)))
    grid.set_tile(123, 39, "stone_slab", slope=SLOPE_DOWN_LEFT)
    grid.set_tile(130, 39, "stone_slab", slope=SLOPE_DOWN_RIGHT)
    for cx in range(124, 130):
        grid.set_tile(cx, 38, "stone_slab", half_block=True)
    grid.set_wall(127, 40, "wood_wall")
    grid.set_wall(127, 41, "wood_wall")
    grid.set_tile(127, 41, "torch")
    for i in range(6):
        sx, sy = 123 - i, 43 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_RIGHT)
        if sx - 1 >= 118:
            grid.set_tile(sx - 1, sy, "wood", slope=SLOPE_UP_LEFT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")

    # ------------------------------------------------------------------
    # 4. HOUSE 1 (FAR LEFT — x=18..34, w=17)
    # ------------------------------------------------------------------
    build_room(grid, 18, floor2_y, 17, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood", wall="boreal_wood_wall", name="Casa 1 - Oficina")
    build_room(grid, 18, top_y, 17, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood", wall="wood_wall", name="Casa 1 - NPC")
    _build_gambrel_roof(grid, 18, 34, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=1, steep_rows=4)

    # ------------------------------------------------------------------
    # 5. BRIDGE 1 (House 1 <-> House 2: x=35..41, w=7)
    # ------------------------------------------------------------------
    _draw_double_bridge(grid, 35, 41, floor1_y, floor2_y)

    # ------------------------------------------------------------------
    # 6. HOUSE 2 (MID LEFT — x=42..61, w=20)
    # ------------------------------------------------------------------
    build_room(grid, 42, floor2_y, 20, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood", wall="boreal_wood_wall", name="Casa 2 - Alquimia")
    build_room(grid, 42, top_y, 20, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood", wall="wood_wall", name="Casa 2 - NPC")
    _build_pointed_gable(grid, 42, 61, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=1)

    # ------------------------------------------------------------------
    # 7. CENTRAL BRIDGE (SHORTENED! x=62..67, w=6)
    # ------------------------------------------------------------------
    _draw_double_bridge(grid, 62, 67, floor1_y, floor2_y)

    # ------------------------------------------------------------------
    # 8. HOUSE 3 (GRAND TRIPLE-PEAK MANOR — x=68..93, w=26)
    # ------------------------------------------------------------------
    build_room(grid, 68, floor2_y, 26, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood", wall="boreal_wood_wall", name="Mansão - Salão Craft")
    build_room(grid, 68, top_y, 13, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood", wall="wood_wall", name="Mansão - Suíte Oeste")
    build_room(grid, 80, top_y, 14, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood", wall="wood_wall", name="Mansão - Suíte Leste")
    # Triple-peaked slate roof
    _build_pointed_gable(grid, 68, 76, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=1)
    _build_pointed_gable(grid, 76, 85, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=0)
    _build_pointed_gable(grid, 85, 93, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=1)

    # ------------------------------------------------------------------
    # 9. BRIDGE 3 (House 3 <-> House 4: x=94..100, w=7)
    # ------------------------------------------------------------------
    _draw_double_bridge(grid, 94, 100, floor1_y, floor2_y)

    # ------------------------------------------------------------------
    # 10. HOUSE 4 (FAR RIGHT — x=101..117, w=17, mirrors House 1)
    # ------------------------------------------------------------------
    build_room(grid, 101, floor2_y, 17, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood", wall="boreal_wood_wall", name="Casa 4 - Troféus")
    build_room(grid, 101, top_y, 17, 9, border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood", wall="wood_wall", name="Casa 4 - NPC")
    _build_gambrel_roof(grid, 101, 117, top_y, roof_tile="stone_slab", back_wall="boreal_wood_wall", overhang=1, steep_rows=4)

    # ------------------------------------------------------------------
    # 11. DOORS, HELLEVATOR HATCH & HAMMERED INTERIOR STAIRS
    # ------------------------------------------------------------------
    # Floor 1 & Floor 2 exterior bridge doors across all 4 houses
    door_xs = (18, 34, 42, 61, 68, 93, 101, 117)
    for dx in door_xs:
        place_door(grid, dx, floor1_y, "wooden_door")
        place_door(grid, dx, floor2_y, "wooden_door")
    # Divider door inside Manor Floor 2
    place_door(grid, 80, floor2_y, "wooden_door")

    # Hellevator floor hatch in Manor Floor 1 (x=79..82)
    for px in range(79, 83):
        grid.set_tile(px, floor1_y, "wood_platform")

    # Interior hammered diagonal stairs (each house connects floor 1 -> floor 2 cleanly)
    # House 1 stair
    for px in range(23, 27):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=31, y_start=37, height=8, direction="left", platform_tile="wood_platform", opening_width=1)
    # House 2 stair
    for px in range(51, 55):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=45, y_start=37, height=8, direction="right", platform_tile="wood_platform", opening_width=1)
    # House 3 Manor stair
    for px in range(75, 79):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=71, y_start=37, height=8, direction="right", platform_tile="wood_platform", opening_width=1)
    grid.set_tile(80, floor2_y, "wood")  # ensure solid sill under Manor divider door
    # House 4 stair
    for px in range(109, 113):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=104, y_start=37, height=8, direction="right", platform_tile="wood_platform", opening_width=1)

    # ------------------------------------------------------------------
    # 12. WINDOWS (Bright Glass Panes in Every Room & Attic)
    # ------------------------------------------------------------------
    windows = [
        # House 1
        (21, 32, 4, 3), (25, 24, 4, 2), (24, 19, 5, 2),
        # House 2
        (45, 32, 5, 3), (49, 24, 5, 2), (49, 18, 5, 2),
        # House 3 Manor
        (71, 32, 5, 3), (85, 32, 5, 3),
        (72, 24, 4, 2), (85, 24, 4, 2),
        (71, 19, 3, 2), (79, 19, 3, 2), (88, 19, 3, 2),
        # House 4
        (110, 32, 4, 3), (106, 24, 4, 2), (107, 19, 5, 2),
    ]
    for wx, wy, ww, wh in windows:
        place_window(grid, wx, wy, ww, wh, "glass_wall")

    # ------------------------------------------------------------------
    # 13. FURNITURE & CRAFTING STATIONS (100% Supported)
    # ------------------------------------------------------------------
    # House 1
    place_multi_tile(grid, 20, floor1_y, "work_bench")
    place_multi_tile(grid, 23, floor1_y, "wooden_chair")
    place_multi_tile(grid, 27, floor2_y, "wooden_table")
    place_multi_tile(grid, 31, floor2_y, "wooden_chair")
    # House 2
    place_multi_tile(grid, 55, floor1_y, "wooden_table")
    place_multi_tile(grid, 59, floor1_y, "wooden_chair")
    place_multi_tile(grid, 45, floor2_y, "wooden_table")
    place_multi_tile(grid, 49, floor2_y, "wooden_chair")
    # House 3 Manor (Crafting Hall + Magic Storage space)
    place_multi_tile(grid, 73, floor1_y, "furnace")
    place_multi_tile(grid, 84, floor1_y, "work_bench")
    place_multi_tile(grid, 87, floor1_y, "iron_anvil")
    place_multi_tile(grid, 90, floor1_y, "wooden_chair")
    place_multi_tile(grid, 70, floor2_y, "wooden_table")
    place_multi_tile(grid, 74, floor2_y, "wooden_chair")
    place_multi_tile(grid, 84, floor2_y, "wooden_table")
    place_multi_tile(grid, 88, floor2_y, "wooden_chair")
    # House 4
    place_multi_tile(grid, 110, floor1_y, "wooden_table")
    place_multi_tile(grid, 114, floor1_y, "wooden_chair")
    place_multi_tile(grid, 104, floor2_y, "wooden_table")
    place_multi_tile(grid, 108, floor2_y, "wooden_chair")

    # ------------------------------------------------------------------
    # 14. WARM TORCHES (Every Room & Attic)
    # ------------------------------------------------------------------
    torches = [
        (20, 32), (32, 32), (20, 24), (32, 24),
        (44, 32), (59, 32), (44, 24), (59, 24),
        (70, 32), (81, 32), (91, 32),
        (70, 24), (78, 24), (82, 24), (91, 24),
        (103, 32), (115, 32), (103, 24), (115, 24),
    ]
    for tx, ty in torches:
        if grid.in_bounds(tx, ty) and grid.get(tx, ty).tile is None:
            grid.set_tile(tx, ty, "torch")

    # ------------------------------------------------------------------
    # 15. LUSH CANOPY CROWNS + PURE-SOLID LIVING WOOD BRANCHES
    # ------------------------------------------------------------------
    _paint_leaf_blob(grid, 25, 16, 15, 11, seed=3)
    _paint_leaf_blob(grid, 52, 13, 18, 12, seed=7)
    _paint_leaf_blob(grid, 80, 12, 20, 12, seed=11)
    _paint_leaf_blob(grid, 110, 16, 15, 11, seed=17)

    # Solid Living Wood branches curving inside each canopy
    _draw_solid_branch(grid, [(25, 16), (25, 12), (19, 10), (15, 14)], thickness=2)
    _draw_solid_branch(grid, [(25, 13), (30, 11), (34, 15)], thickness=1)
    _draw_solid_branch(grid, [(52, 13), (51, 9), (45, 7), (41, 11)], thickness=2)
    _draw_solid_branch(grid, [(52, 10), (57, 8), (62, 12)], thickness=2)
    _draw_solid_branch(grid, [(76, 14), (75, 9), (69, 7), (65, 10)], thickness=2)
    _draw_solid_branch(grid, [(84, 14), (86, 9), (92, 7), (96, 11)], thickness=2)
    _draw_solid_branch(grid, [(109, 16), (110, 12), (116, 10), (120, 14)], thickness=2)
    _draw_solid_branch(grid, [(110, 13), (105, 11), (101, 15)], thickness=1)

    # Delicate hanging leaf vines beneath bridges & canopy edges
    for vx, vy, vl in ((37, 23, 5), (39, 25, 4), (64, 24, 5), (96, 23, 5), (98, 25, 4)):
        _draw_hanging_vine(grid, vx, vy, vl)

    # ------------------------------------------------------------------
    # 16. PLAYER 2x3 REFERENCE SILHOUETTES
    # ------------------------------------------------------------------
    grid.add_player_marker(21, floor2_y - 1)   # House 1 upper
    grid.add_player_marker(52, floor2_y - 1)   # House 2 upper
    grid.add_player_marker(80, floor1_y - 1)   # Manor Hall above Hellevator
    grid.add_player_marker(108, floor2_y - 1)  # House 4 upper

    return grid


def run_pipeline() -> None:
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = build_vila_arvore_v4()
    report = validate_grid(grid)
    print(report.summary())

    preview_path = render_preview(grid, out_dir / "vila_arvore_v4_preview.png", cell_size=10)
    bom_path = write_bom_markdown(grid, out_dir / "vila_arvore_v4_bom.md")
    json_path = export_grid_debug_json(grid, out_dir / "vila_arvore_v4_debug.json")

    print(f"Preview: {preview_path}")
    print(f"BOM:     {bom_path}")
    print(f"Debug:   {json_path}")

    if not report.ok:
        sys.exit(1)

    twpack_path = save_twpack(
        grid,
        out_dir / "vila_arvore_v4.twpack",
        description="Vila Arvore V4 (136x58): 4 casas elevadas com pontes duplas, ponte central curta (6 blocos), gazebos cobertos, base de pedra e Hellevator.",
    )
    print(f"TWPack:  {twpack_path}")


if __name__ == "__main__":
    run_pipeline()
