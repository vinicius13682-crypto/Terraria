"""Elevated 4-module Treehouse Village V3 — faithful to the user's reference image.

Key visual upgrades over V2 to match the reference closely:
- Undulating forest floor with two shallow pond basins (far left & far right)
  framed by grassy leaf tops and stone beds (ready to fill with water buckets
  in-game since TerraWorld Blueprints has "Place liquids" off by default).
- 5 thick, organically flared Living Wood trunks with tight diagonal knee-braces
  fanning right beneath the heavy timber decks + tall slender stilts.
- Bold 2-layer slate (stone_slab) pointed A-frame roofs with dark contrast.
- Iconic stepped bridges with wooden railing posts and hanging green vines.
- Grand Manor center hall featuring the signature triangular A-frame staircase
  arch (/ \\) framing the central doorway & player, aligned directly beneath
  the centered dormer gable.
- Rich darker interior walls (boreal_wood_wall / wood_wall) making bright glass
  windows and warm torches pop, just like the reference image.
- Lush wavy multi-tone leaf canopies with subtle branch accents peeking through.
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


def _build_bold_gable(
    grid: Grid,
    x_left: int,
    x_right: int,
    y_base: int,
    *,
    roof_tile: str = "stone_slab",
    trim_tile: str = "boreal_wood",
    back_wall: str = "boreal_wood_wall",
    overhang: int = 1,
) -> int:
    """Build a bold pointed 1:1 A-frame gable roof with dark attic wall fill."""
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
        elif rx - lx == 1:
            grid.set_tile(lx, y, roof_tile, slope=SLOPE_DOWN_LEFT)
            grid.set_tile(rx, y, roof_tile, slope=SLOPE_DOWN_RIGHT)
            break
        else:
            grid.set_tile(lx, y, roof_tile, slope=SLOPE_DOWN_LEFT)
            grid.set_tile(rx, y, roof_tile, slope=SLOPE_DOWN_RIGHT)
            # Inner timber backing for bold roof weight
            if rx - lx >= 4:
                if grid.in_bounds(lx + 1, y):
                    grid.set_tile(lx + 1, y, trim_tile, slope=SLOPE_UP_RIGHT)
                if grid.in_bounds(rx - 1, y):
                    grid.set_tile(rx - 1, y, trim_tile, slope=SLOPE_UP_LEFT)
        lx += 1
        rx -= 1
        row += 1
    return max(0, y_base - 1 - row)


def _draw_flared_trunk(
    grid: Grid,
    cx: int,
    y_deck: int,
    y_ground: int,
    half_w: int = 2,
    *,
    brace_len: int = 4,
) -> None:
    """Draw a sturdy flared Living Wood trunk with tight diagonal knee-braces."""
    span = max(1, y_ground - y_deck)
    for y in range(y_deck + 1, y_ground + 2):
        if y >= grid.height:
            break
        t = min(1.0, (y - y_deck) / span)
        hw = half_w
        if t > 0.68:
            hw += 1
        if t > 0.86:
            hw += 1
        for dx in range(-hw, hw + 1):
            tx = cx + dx
            if not grid.in_bounds(tx, y):
                continue
            grid.set_wall(tx, y, None)
            grid.set_tile(tx, y, "living_wood")

    # Tight diagonal wooden knee-braces right beneath the deck beam
    for i in range(1, brace_len + 1):
        by = y_deck + i
        if by >= y_ground:
            break
        lx = cx - half_w - (brace_len + 1 - i)
        rx = cx + half_w + (brace_len + 1 - i)
        if grid.in_bounds(lx, by) and grid.get(lx, by).tile is None:
            grid.set_tile(lx, by, "wood", slope=SLOPE_UP_LEFT)
        if grid.in_bounds(rx, by) and grid.get(rx, by).tile is None:
            grid.set_tile(rx, by, "wood", slope=SLOPE_UP_RIGHT)


def _draw_railing_deck(grid: Grid, x_start: int, x_end: int, y_deck: int, *, post_step: int = 2) -> None:
    """Draw heavy deck floor with evenly spaced vertical railing posts."""
    for x in range(x_start, x_end + 1):
        grid.set_tile(x, y_deck, "boreal_wood" if x % 2 == 0 else "wood")
        if (x - x_start) % post_step == 0 and grid.get(x, y_deck - 1).tile is None:
            grid.set_tile(x, y_deck - 1, "wood_beam")


def _draw_hanging_vine(grid: Grid, x: int, y_start: int, length: int) -> None:
    """Draw delicate hanging green vine wall strips beneath a bridge or canopy."""
    for i in range(length):
        y = y_start + i
        if grid.in_bounds(x, y) and grid.get(x, y).tile is None and grid.get(x, y).wall is None:
            grid.set_wall(x, y, "living_leaf_wall")


def _paint_leaf_blob(
    grid: Grid,
    cx: int,
    cy: int,
    rx: int,
    ry: int,
    *,
    branch_seed: int = 1,
) -> None:
    """Paint lush wavy leaf canopy with subtle warm wood branch peeks inside."""
    for y in range(max(0, cy - ry), min(grid.height, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(grid.width, cx + rx + 1)):
            dx = (x - cx) / max(1, rx)
            dy = (y - cy) / max(1, ry)
            dist = dx * dx + dy * dy
            wobble = 0.11 * (((x * 19 + y * 13 + branch_seed) % 5) - 2)
            if dist + wobble > 1.0:
                continue
            cell = grid.get(x, y)
            if cell.tile is not None or cell.wall is not None:
                continue
            # Occasional warm brown branch accent hidden deep in the crown
            if dist < 0.42 and ((x * 5 + y * 11 + branch_seed) % 13 == 0):
                grid.set_wall(x, y, "living_wood_wall")
            else:
                grid.set_wall(x, y, "living_leaf_wall")
            if dist + wobble > 0.28:
                grid.set_tile(x, y, "living_leaf")


def build_vila_arvore_v3() -> Grid:
    grid = Grid(width=128, height=64, name="vila_arvore_calamity", stage="pre_hardmode")

    deck_y = 43
    floor2_y = 35
    floor3_y = 27
    base_ground_y = 57

    # ------------------------------------------------------------------
    # 1. UNDULATING FOREST FLOOR WITH TWO SHALLOW POND BASINS
    # ------------------------------------------------------------------
    # Far-left basin (x=0..12) & right basin (x=88..104) ready for water buckets
    for x in range(0, 128):
        if x <= 11:
            gy = 59  # shallow left pond bed
        elif 12 <= x <= 19:
            gy = 58
        elif 20 <= x <= 32:
            gy = 56
        elif 33 <= x <= 54:
            gy = 57
        elif 55 <= x <= 84:
            gy = 56
        elif 85 <= x <= 102:
            gy = 59  # shallow right pond bed
        elif 103 <= x <= 115:
            gy = 56
        else:
            gy = 59  # shallow far-right pond bed under right staircase

        # Hellevator brick opening centered at note #3 (88, 60): shaft x=87..90
        if 87 <= x <= 90:
            grid.set_tile(x, 56, "wood_platform")
            for y in range(57, 64):
                grid.set_wall(x, y, "stone_slab_wall")
            continue

        # Green grassy-leaf accent rim on dry soil hills (purely decorative)
        is_pond = x <= 11 or (85 <= x <= 102)
        top_tile = "stone" if is_pond else "dirt"
        grid.set_tile(x, gy, top_tile)
        if not is_pond and x % 2 == 0 and gy > 55:
            grid.set_wall(x, gy, "living_leaf_wall")
        for y in range(gy + 1, 64):
            grid.set_tile(x, y, "stone" if y >= 61 else "dirt")
            grid.set_wall(x, y, "stone_wall")

    # Hellevator collar centered around x=88..89
    for y in range(56, 64):
        grid.set_tile(86, y, "gray_brick")
        grid.set_tile(91, y, "gray_brick")
        grid.set_wall(86, y, "stone_wall")
        grid.set_wall(91, y, "stone_wall")

    # ------------------------------------------------------------------
    # 2. FIVE FLARED LIVING WOOD TRUNKS + TIGHT KNEE-BRACES + STILTS
    # ------------------------------------------------------------------
    _draw_flared_trunk(grid, 25, deck_y, 56, half_w=2, brace_len=4)
    _draw_flared_trunk(grid, 45, deck_y, 57, half_w=2, brace_len=4)
    _draw_flared_trunk(grid, 62, deck_y, 56, half_w=2, brace_len=4)
    _draw_flared_trunk(grid, 78, deck_y, 56, half_w=2, brace_len=4)
    _draw_flared_trunk(grid, 97, deck_y, 59, half_w=2, brace_len=4)

    # Extra slender Wooden Beam stilts reaching right down into the terrain/basins
    for sx in (36, 53, 86, 108):
        for y in range(deck_y + 1, 60):
            if grid.get(sx, y).tile is not None:
                break
            grid.set_tile(sx, y, "wood_beam")

    # Hanging green vines beneath bridges & canopy edges (like reference!)
    _draw_hanging_vine(grid, 35, 36, 4)
    _draw_hanging_vine(grid, 55, deck_y + 1, 6)
    _draw_hanging_vine(grid, 56, deck_y + 1, 4)

    # ------------------------------------------------------------------
    # 3. LEFT EXTERIOR STAIRCASE — FULL ARCHITECTURAL DETAIL (GUIDE 1-6)
    # ------------------------------------------------------------------
    # 1. Lower flight (6 steps, 1:1 rising up-right /): (0,56) -> (5,51)
    for i in range(6):
        sx = i
        sy = 56 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_LEFT)
        if grid.in_bounds(sx + 1, sy):
            grid.set_tile(sx + 1, sy, "wood", slope=SLOPE_UP_RIGHT)
        # (1) Fence railing climbing above lower flight
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
        if grid.in_bounds(sx, sy - 2) and i % 2 == 0:
            grid.set_wall(sx, sy - 2, "wood_fence")

    # 5-block horizontal mid-landing ("descanso") at y=50, x=6..10
    grid.set_tile(6, 50, "wood", slope=SLOPE_DOWN_LEFT)
    for px in (7, 8, 9, 10):
        grid.set_tile(px, 50, "wood")
    # (1) Fence guardrail across the landing
    for fx in range(6, 11):
        grid.set_wall(fx, 49, "wood_fence")

    # (4) Vertical wood_beam posts framing the covered gazebo landing
    for py in range(46, 50):
        grid.set_tile(6, py, "wood_beam")
        grid.set_tile(10, py, "wood_beam")
    # (5) Mini pitched slate gazebo roof + hanging warm lantern
    grid.set_tile(5, 45, "stone_slab", slope=SLOPE_DOWN_LEFT)
    grid.set_tile(6, 45, "stone_slab", half_block=True)
    grid.set_tile(7, 45, "stone_slab")
    grid.set_tile(8, 45, "stone_slab")
    grid.set_tile(9, 45, "stone_slab")
    grid.set_tile(10, 45, "stone_slab", half_block=True)
    grid.set_tile(11, 45, "stone_slab", slope=SLOPE_DOWN_RIGHT)
    for cx in range(7, 10):
        grid.set_tile(cx, 44, "stone_slab", half_block=True)
    grid.set_wall(8, 46, "wood_wall")
    grid.set_wall(8, 47, "wood_wall")
    grid.set_tile(8, 47, "torch")

    # (3) Reinforced double pillar (3-wide: boreal_wood sides + wood_wall core)
    for y in range(51, 58):
        grid.set_tile(7, y, "boreal_wood")
        grid.set_wall(8, y, "living_wood_wall")
        grid.set_tile(9, y, "boreal_wood")
    # (2) Diagonal knee-braces hugging the double pillar & supporting upper stair
    grid.set_tile(6, 51, "wood", slope=SLOPE_UP_LEFT)
    grid.set_tile(10, 51, "wood", slope=SLOPE_UP_RIGHT)
    grid.set_tile(11, 51, "wood", slope=SLOPE_UP_RIGHT)
    grid.set_tile(12, 50, "wood", slope=SLOPE_UP_RIGHT)

    # (6) Heavy 5-wide stone plinth foundation anchored into the pond bed
    for sx in range(6, 11):
        grid.set_tile(sx, 58, "stone_slab" if sx in (7, 8, 9) else "gray_brick")
        grid.set_tile(sx, 59, "gray_brick")

    # Upper flight (6 steps, 1:1 rising up-right /): (11,49) -> (16,44) -> (16,43)
    for i in range(6):
        sx = 11 + i
        sy = 49 - i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_LEFT)
        if sx + 1 <= 16:
            grid.set_tile(sx + 1, sy, "wood", slope=SLOPE_UP_RIGHT)
        # (1) Fence railing climbing above upper flight
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
        if grid.in_bounds(sx, sy - 2) and i % 2 == 0 and sy - 2 > deck_y:
            grid.set_wall(sx, sy - 2, "wood_fence")

    # Porch sill & warm balcony lantern right beside the door
    grid.set_tile(16, deck_y, "wood")
    grid.set_wall(15, deck_y - 1, "wood_fence")
    grid.set_wall(16, deck_y - 1, "wood_fence")
    grid.set_wall(16, deck_y - 2, "wood_wall")
    grid.set_wall(16, deck_y - 3, "wood_wall")
    grid.set_tile(16, deck_y - 3, "torch")

    # ------------------------------------------------------------------
    # 4. MODULE 1 — FAR-LEFT COTTAGE (Alchemy & Workshop + Loft NPC)
    # ------------------------------------------------------------------
    build_room(
        grid, x=17, y=floor2_y, width=17, height=9,
        border_tile="boreal_wood", floor_tile="boreal_wood", ceiling_tile="wood",
        wall="boreal_wood_wall", name="Estufa & Alquimia",
    )
    build_room(
        grid, x=17, y=floor3_y + 2, width=11, height=7,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood",
        wall="wood_wall", name="Sótão Alquimia",
    )
    _build_bold_gable(grid, 17, 27, floor3_y + 2, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=1)
    # Right wing eave cap on lower cottage
    for ex in range(28, 35):
        grid.set_tile(ex, floor2_y, "stone_slab", slope=SLOPE_NONE)
        if ex < 34:
            grid.set_tile(ex, floor2_y - 1, "stone_slab", half_block=True)
    grid.set_tile(34, floor2_y - 1, "stone_slab", slope=SLOPE_DOWN_RIGHT)

    # ------------------------------------------------------------------
    # 5. STEPPED BRIDGE 1 (Cottage -> Mid-Left Hut)
    # ------------------------------------------------------------------
    _draw_railing_deck(grid, 34, 38, deck_y, post_step=2)

    # ------------------------------------------------------------------
    # 6. MODULE 2 — MID-LEFT TALL HUT (2-Story NPC Tower)
    # ------------------------------------------------------------------
    build_room(
        grid, x=39, y=floor2_y, width=12, height=9,
        border_tile="boreal_wood", floor_tile="boreal_wood", ceiling_tile="wood",
        wall="wood_wall", name="Torre Pylon Inferior",
    )
    build_room(
        grid, x=39, y=floor3_y + 1, width=12, height=8,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood",
        wall="boreal_wood_wall", name="Torre Pylon Superior",
    )
    _build_bold_gable(grid, 39, 50, floor3_y + 1, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=1)

    # ------------------------------------------------------------------
    # 7. STEPPED BRIDGE 2 (Mid-Left Hut -> Grand Manor)
    # ------------------------------------------------------------------
    _draw_railing_deck(grid, 51, 55, deck_y, post_step=2)

    # ------------------------------------------------------------------
    # 8. MODULE 3 — GRAND CENTRAL-RIGHT MANOR (3 Floors + Iconic A-Frame Hall)
    # ------------------------------------------------------------------
    build_room(
        grid, x=56, y=floor2_y, width=34, height=9,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood",
        wall="boreal_wood_wall", name="Salão Principal",
    )
    build_room(
        grid, x=56, y=floor3_y, width=12, height=9,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Suíte Oeste",
    )
    build_room(
        grid, x=67, y=floor3_y, width=12, height=9,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood",
        wall="boreal_wood_wall", name="Galeria Central", register_room=False,
    )
    build_room(
        grid, x=78, y=floor3_y, width=12, height=9,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="wood",
        wall="wood_wall", name="Suíte Leste",
    )

    # Bold Triple-Peak Roof (Left Gable + Center Dormer + Right Gable)
    _build_bold_gable(grid, 56, 68, floor3_y, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=1)
    _build_bold_gable(grid, 77, 89, floor3_y, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=1)
    for y in range(22, floor3_y):
        for x in range(67, 79):
            grid.set_wall(x, y, "stone_slab_wall")
    for x in range(67, 79):
        grid.set_tile(x, 22, "stone_slab", slope=SLOPE_NONE)
        if x < 69 or x > 76:
            grid.set_tile(x, 21, "stone_slab", half_block=True)
    _build_bold_gable(grid, 69, 76, floor3_y, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=0)

    # ------------------------------------------------------------------
    # 9. MODULE 4 — FAR-RIGHT ANNEX COTTAGE & SCENIC BALCONY
    # ------------------------------------------------------------------
    build_room(
        grid, x=89, y=floor2_y, width=17, height=9,
        border_tile="boreal_wood", floor_tile="boreal_wood", ceiling_tile="wood",
        wall="boreal_wood_wall", name="Ala Leste Troféus",
    )
    build_room(
        grid, x=96, y=floor3_y + 3, width=10, height=6,
        border_tile="boreal_wood", floor_tile="wood", ceiling_tile="boreal_wood",
        wall="wood_wall", name="Mirante Leste",
    )
    _build_bold_gable(grid, 96, 105, floor3_y + 3, roof_tile="stone_slab", trim_tile="boreal_wood", back_wall="boreal_wood_wall", overhang=1)
    _draw_railing_deck(grid, 106, 112, deck_y, post_step=2)

    # Mirrored right-side exterior staircase — FULL ARCHITECTURAL DETAIL (GUIDE 1-6)
    # Upper flight (6 steps, 1:1 descending down-right \): (111,44) -> (116,49)
    for i in range(6):
        sx = 111 + i
        sy = 44 + i
        grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_RIGHT)
        if sx - 1 >= 111:
            grid.set_tile(sx - 1, sy, "wood", slope=SLOPE_UP_LEFT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
        if grid.in_bounds(sx, sy - 2) and i % 2 == 0 and sy - 2 > deck_y:
            grid.set_wall(sx, sy - 2, "wood_fence")
    grid.set_tile(111, deck_y, "wood")

    # 5-block horizontal mid-landing ("descanso") at y=50, x=117..121
    for px in (117, 118, 119, 120):
        grid.set_tile(px, 50, "wood")
    grid.set_tile(121, 50, "wood", slope=SLOPE_DOWN_RIGHT)
    for fx in range(117, 122):
        grid.set_wall(fx, 49, "wood_fence")

    # (4) Vertical wood_beam posts framing the covered gazebo landing
    for py in range(46, 50):
        grid.set_tile(117, py, "wood_beam")
        grid.set_tile(121, py, "wood_beam")
    # (5) Mini pitched slate gazebo roof + hanging warm lantern
    grid.set_tile(116, 45, "stone_slab", slope=SLOPE_DOWN_LEFT)
    grid.set_tile(117, 45, "stone_slab", half_block=True)
    grid.set_tile(118, 45, "stone_slab")
    grid.set_tile(119, 45, "stone_slab")
    grid.set_tile(120, 45, "stone_slab")
    grid.set_tile(121, 45, "stone_slab", half_block=True)
    grid.set_tile(122, 45, "stone_slab", slope=SLOPE_DOWN_RIGHT)
    for cx in range(118, 121):
        grid.set_tile(cx, 44, "stone_slab", half_block=True)
    grid.set_wall(119, 46, "wood_wall")
    grid.set_wall(119, 47, "wood_wall")
    grid.set_tile(119, 47, "torch")

    # (3) Reinforced double pillar (3-wide: boreal_wood sides + wood_wall core)
    for y in range(51, 58):
        grid.set_tile(118, y, "boreal_wood")
        grid.set_wall(119, y, "living_wood_wall")
        grid.set_tile(120, y, "boreal_wood")
    # (2) Diagonal knee-braces hugging the double pillar & supporting upper stair
    grid.set_tile(117, 51, "wood", slope=SLOPE_UP_LEFT)
    grid.set_tile(116, 51, "wood", slope=SLOPE_UP_LEFT)
    grid.set_tile(115, 50, "wood", slope=SLOPE_UP_LEFT)
    grid.set_tile(121, 51, "wood", slope=SLOPE_UP_RIGHT)

    # (6) Heavy 5-wide stone plinth foundation anchored into the pond bed
    for sx in range(117, 122):
        grid.set_tile(sx, 58, "stone_slab" if sx in (118, 119, 120) else "gray_brick")
        grid.set_tile(sx, 59, "gray_brick")

    # Lower flight (6 steps, 1:1 descending down-right \): (122,51) -> (127,56)
    for i in range(6):
        sx = 122 + i
        sy = 51 + i
        if grid.in_bounds(sx, sy):
            grid.set_tile(sx, sy, "wood", slope=SLOPE_DOWN_RIGHT)
        if grid.in_bounds(sx - 1, sy):
            grid.set_tile(sx - 1, sy, "wood", slope=SLOPE_UP_LEFT)
        if grid.in_bounds(sx, sy - 1):
            grid.set_wall(sx, sy - 1, "wood_fence")
        if grid.in_bounds(sx, sy - 2) and i % 2 == 0:
            grid.set_wall(sx, sy - 2, "wood_fence")

    # Warm lantern on the right balcony matching the left porch
    grid.set_wall(110, deck_y - 1, "wood_fence")
    grid.set_wall(111, deck_y - 1, "wood_fence")
    grid.set_wall(110, deck_y - 2, "wood_wall")
    grid.set_wall(110, deck_y - 3, "wood_wall")
    grid.set_tile(110, deck_y - 3, "torch")

    # ------------------------------------------------------------------
    # 10. WINDOWS (Bright Glass Panes Popping Against Dark Walls)
    # ------------------------------------------------------------------
    place_window(grid, 21, 37, 5, 3, "glass_wall")
    place_window(grid, 20, 31, 4, 2, "glass_wall")
    place_window(grid, 42, 37, 6, 3, "glass_wall")
    place_window(grid, 42, 30, 6, 3, "glass_wall")
    # Grand Manor windows
    place_window(grid, 60, 37, 6, 3, "glass_wall")
    place_window(grid, 79, 37, 6, 3, "glass_wall")
    place_window(grid, 59, 29, 5, 3, "glass_wall")
    place_window(grid, 70, 29, 6, 3, "glass_wall")
    place_window(grid, 81, 29, 5, 3, "glass_wall")
    # Gable attic windows
    place_window(grid, 60, 22, 4, 2, "glass_wall")
    place_window(grid, 71, 23, 4, 2, "glass_wall")
    place_window(grid, 81, 22, 4, 2, "glass_wall")
    # Far-right annex windows
    place_window(grid, 94, 37, 5, 3, "glass_wall")
    place_window(grid, 99, 31, 4, 2, "glass_wall")

    # ------------------------------------------------------------------
    # 11. DOORS & ICONIC A-FRAME / HAMMERED STAIRCASES
    # ------------------------------------------------------------------
    for dx in (17, 33, 39, 50, 56, 89, 105):
        place_door(grid, dx, deck_y, "wooden_door")
    for dx in (67, 78):
        place_door(grid, dx, floor2_y, "wooden_door")

    # Hellevator floor hatch right above note #3 shaft (x=87..90), keeping door sill at x=89 solid!
    for px in range(85, 89):
        grid.set_tile(px, deck_y, "wood_platform")
    grid.set_tile(89, deck_y, "wood")

    # Grand Manor Outward V-Staircase (\ /) rising from center toward the side wings!
    for px in range(59, 64):
        grid.set_tile(px, floor2_y, "wood_platform")
    for px in range(81, 86):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=68, y_start=42, height=8, direction="left", platform_tile="wood_platform", opening_width=1)
    build_platform_stairs(grid, x_start=77, y_start=42, height=8, direction="right", platform_tile="wood_platform", opening_width=1)
    # Restore solid sills beneath doors at x=67 and x=78
    grid.set_tile(67, floor2_y, "wood")
    grid.set_tile(78, floor2_y, "wood")

    # Left Cottage loft stair
    for px in range(21, 25):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=29, y_start=41, height=7, direction="left", platform_tile="wood_platform", opening_width=1)

    # Mid-left Hut stair
    for px in range(44, 48):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=42, y_start=41, height=7, direction="right", platform_tile="wood_platform", opening_width=1)

    # Far-right annex stair
    for px in range(98, 102):
        grid.set_tile(px, floor2_y, "wood_platform")
    build_platform_stairs(grid, x_start=93, y_start=41, height=7, direction="right", platform_tile="wood_platform", opening_width=1)

    # ------------------------------------------------------------------
    # 12. FURNITURE & CRAFTING STATIONS (100% Supported)
    # ------------------------------------------------------------------
    place_multi_tile(grid, 19, deck_y, "wooden_table")
    place_multi_tile(grid, 23, deck_y, "wooden_chair")
    place_multi_tile(grid, 25, deck_y, "work_bench")
    place_multi_tile(grid, 19, floor2_y, "wooden_table")
    place_multi_tile(grid, 23, floor2_y, "wooden_chair")

    place_multi_tile(grid, 41, deck_y, "wooden_table")
    place_multi_tile(grid, 45, deck_y, "wooden_chair")
    place_multi_tile(grid, 41, floor2_y, "wooden_table")
    place_multi_tile(grid, 45, floor2_y, "wooden_chair")

    place_multi_tile(grid, 58, deck_y, "work_bench")
    place_multi_tile(grid, 61, deck_y, "furnace")
    place_multi_tile(grid, 82, deck_y, "iron_anvil")
    place_multi_tile(grid, 85, deck_y, "wooden_chair")
    place_multi_tile(grid, 76, deck_y, "wooden_table")

    place_multi_tile(grid, 58, floor2_y, "wooden_table")
    place_multi_tile(grid, 62, floor2_y, "wooden_chair")
    place_multi_tile(grid, 81, floor2_y, "wooden_table")
    place_multi_tile(grid, 85, floor2_y, "wooden_chair")

    place_multi_tile(grid, 92, deck_y, "wooden_table")
    place_multi_tile(grid, 96, deck_y, "wooden_chair")
    place_multi_tile(grid, 98, floor2_y, "wooden_table")
    place_multi_tile(grid, 102, floor2_y, "wooden_chair")

    # ------------------------------------------------------------------
    # 13. WARM TORCHES FLANKING EVERY WINDOW
    # ------------------------------------------------------------------
    torches = [
        (19, 37), (31, 37), (19, 30), (25, 30),
        (41, 37), (48, 37), (41, 29), (48, 29),
        (58, 37), (67, 37), (78, 37), (87, 37),
        (58, 29), (65, 29), (69, 29), (76, 29), (80, 29), (87, 29),
        (92, 37), (103, 37), (98, 32), (103, 32),
    ]
    for tx, ty in torches:
        if grid.in_bounds(tx, ty) and grid.get(tx, ty).tile is None:
            grid.set_tile(tx, ty, "torch")

    # ------------------------------------------------------------------
    # 14. LUSH MULTI-LAYERED CANOPY CROWNS + SOLID LIVING WOOD BRANCHES
    # ------------------------------------------------------------------
    _paint_leaf_blob(grid, 22, 22, 14, 11, branch_seed=3)
    _paint_leaf_blob(grid, 11, 29, 8, 6, branch_seed=7)
    _paint_leaf_blob(grid, 43, 21, 13, 11, branch_seed=11)
    _paint_leaf_blob(grid, 64, 14, 19, 12, branch_seed=17)
    _paint_leaf_blob(grid, 84, 16, 17, 12, branch_seed=23)
    _paint_leaf_blob(grid, 101, 24, 13, 11, branch_seed=29)

    # Real solid Living Wood branches/limbs inside the canopies (only in leaf/empty cells)
    def _draw_solid_branch(points: list[tuple[int, int]], thickness: int = 1) -> None:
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

    # Tree 1 (left cottage) branches
    _draw_solid_branch([(22, 19), (22, 16), (17, 14), (13, 17)], thickness=2)
    _draw_solid_branch([(22, 16), (26, 15), (29, 19)], thickness=1)
    _draw_solid_branch([(16, 29), (12, 27), (9, 29)], thickness=1)
    # Tree 2 (mid-left hut) branches
    _draw_solid_branch([(44, 19), (44, 15), (39, 14), (36, 17)], thickness=2)
    _draw_solid_branch([(44, 16), (48, 15), (51, 18)], thickness=1)
    # Tree 3 & 4 (Grand Manor giant twin canopy) branches
    _draw_solid_branch([(62, 17), (61, 11), (55, 8), (50, 11)], thickness=2)
    _draw_solid_branch([(62, 12), (66, 9), (71, 7)], thickness=2)
    _draw_solid_branch([(78, 17), (79, 12), (84, 9), (90, 12)], thickness=2)
    _draw_solid_branch([(79, 13), (75, 10), (72, 11)], thickness=2)
    # Tree 5 (far-right annex) branches
    _draw_solid_branch([(100, 23), (101, 19), (106, 18), (110, 21)], thickness=2)
    _draw_solid_branch([(101, 20), (96, 19)], thickness=1)

    # ------------------------------------------------------------------
    # 15. PLAYER 2x3 REFERENCE SILHOUETTES
    # ------------------------------------------------------------------
    grid.add_player_marker(72, deck_y - 1)   # Center of A-frame hall arch
    grid.add_player_marker(22, floor2_y - 1) # Left cottage loft
    grid.add_player_marker(46, floor2_y - 1) # Mid-left hut loft
    grid.add_player_marker(101, floor2_y - 1)# Far-right annex loft

    return grid


def run_pipeline() -> None:
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = build_vila_arvore_v3()
    report = validate_grid(grid)
    print(report.summary())

    preview_path = render_preview(grid, out_dir / "vila_arvore_calamity_preview.png", cell_size=11)
    bom_path = write_bom_markdown(grid, out_dir / "vila_arvore_calamity_bom.md")
    json_path = export_grid_debug_json(grid, out_dir / "vila_arvore_calamity_debug.json")

    print(f"Preview: {preview_path}")
    print(f"BOM:     {bom_path}")
    print(f"Debug:   {json_path}")

    if not report.ok:
        sys.exit(1)

    twpack_path = save_twpack(
        grid,
        out_dir / "vila_arvore_calamity.twpack",
        description="Vila Arvore Calamity V3 (118x64): fiel a referencia com telhados duplos A-frame, hall central em A, paredes escuras, pontes com guarda-corpo, cipos e bacias de lago.",
    )
    print(f"TWPack:  {twpack_path}")


if __name__ == "__main__":
    run_pipeline()
