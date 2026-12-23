"""High-level architectural primitives for Terraria 2D blueprints."""

from __future__ import annotations

from typing import Literal, Optional

from src.grid import (
    SLOPE_DOWN_LEFT,
    SLOPE_DOWN_RIGHT,
    SLOPE_NONE,
    Grid,
)
from src.palettes import TILE_CATALOG


FRAME_STRIDE = 18  # Terraria tile frame step: 16px sprite + 2px padding


def place_multi_tile(
    grid: Grid,
    x_left: int,
    y_floor: int,
    tile_name: str,
) -> tuple[int, int]:
    """Place a multi-tile furniture item resting on top of ``y_floor``.

    ``y_floor`` is the Y coordinate of the solid floor block beneath the item.
    The item occupies ``y_floor - height`` through ``y_floor - 1``.
    Returns the top-left coordinate ``(x_left, y_top)``.
    """
    spec = TILE_CATALOG.get(tile_name)
    if spec is None:
        raise ValueError(f"Unknown tile material: {tile_name!r}")
    w, h = spec.size
    y_top = y_floor - h
    for dy in range(h):
        for dx in range(w):
            tx, ty = x_left + dx, y_top + dy
            grid.set_tile(
                tx,
                ty,
                tile_name,
                frame_x=dx * FRAME_STRIDE,
                frame_y=dy * FRAME_STRIDE,
            )
    return x_left, y_top


def build_foundation_skirt(
    grid: Grid,
    x: int,
    y_floor: int,
    width: int,
    depth: int = 6,
    *,
    outer_tile: str = "gray_brick",
    fill_wall: Optional[str] = "stone_wall",
    fill_core_tile: Optional[str] = "stone",
) -> None:
    """Build a 5-8 block deep foundation skirt below the ground floor.

    Anchors the structure visually and physically onto uneven survival terrain.
    """
    if not (5 <= depth <= 8):
        raise ValueError(f"Foundation skirt depth must be between 5 and 8, got {depth}")

    for dy in range(1, depth + 1):
        y = y_floor + dy
        if not grid.in_bounds(x, y):
            continue
        for dx in range(width):
            tx = x + dx
            if not grid.in_bounds(tx, y):
                continue
            is_edge = dx == 0 or dx == width - 1
            if fill_wall is not None:
                grid.set_wall(tx, y, fill_wall)
            if is_edge or dy == 1 or dy == depth:
                grid.set_tile(tx, y, outer_tile)
            elif fill_core_tile is not None:
                grid.set_tile(tx, y, fill_core_tile)


def build_room(
    grid: Grid,
    x: int,
    y: int,
    width: int,
    height: int,
    *,
    border_tile: str = "wood",
    wall: Optional[str] = "wood_wall",
    floor_tile: Optional[str] = None,
    ceiling_tile: Optional[str] = None,
    name: Optional[str] = None,
    register_room: bool = True,
) -> None:
    """Build an enclosed rectangular room including border walls, floor, ceiling, and background wall."""
    if width < 5 or height < 5:
        raise ValueError(f"Room too small: {width}x{height} (minimum 5x5 including borders)")

    f_tile = floor_tile or border_tile
    c_tile = ceiling_tile or border_tile

    # Interior clear + background wall
    grid.clear_rect(x + 1, y + 1, width - 2, height - 2, walls=False)
    if wall is not None:
        grid.fill_rect_walls(x, y, width, height, wall)

    # Top and bottom edges
    for dx in range(width):
        grid.set_tile(x + dx, y, c_tile)
        grid.set_tile(x + dx, y + height - 1, f_tile)

    # Left and right edges
    for dy in range(1, height - 1):
        grid.set_tile(x, y + dy, border_tile)
        grid.set_tile(x + width - 1, y + dy, border_tile)

    if register_room and name is not None:
        grid.add_room_meta(name=name, x=x, y=y, width=width, height=height)


def build_sloped_roof(
    grid: Grid,
    x: int,
    y_base: int,
    width: int,
    *,
    tile: str = "red_brick",
    wall: Optional[str] = "plank_wall",
    overhang: int = 1,
    thickness: int = 1,
    peak_height: Optional[int] = None,
) -> int:
    """Build a pitched gable roof with sloped outer tiles resting above ``y_base``.

    ``y_base`` is the Y coordinate of the top ceiling row of the structure below.
    Returns the Y coordinate of the roof apex.
    """
    total_w = width + 2 * overhang
    start_x = x - overhang
    half = (total_w + 1) // 2
    max_h = peak_height if peak_height is not None else min(half, 10)
    y_apex = y_base - max_h

    for step in range(max_h):
        row_y = y_base - 1 - step
        left_x = start_x + step
        right_x = start_x + total_w - 1 - step

        if left_x > right_x:
            break

        # Fill interior attic wall between outer roof slopes
        if wall is not None:
            for wx in range(left_x + 1, right_x):
                if grid.in_bounds(wx, row_y):
                    grid.set_wall(wx, row_y, wall)

        # Left slope edge
        for t in range(thickness):
            lx = left_x + t
            if grid.in_bounds(lx, row_y):
                slope = SLOPE_DOWN_LEFT if t == 0 and left_x < right_x else SLOPE_NONE
                grid.set_tile(lx, row_y, tile, slope=slope)

        # Right slope edge
        for t in range(thickness):
            rx = right_x - t
            if grid.in_bounds(rx, row_y):
                slope = SLOPE_DOWN_RIGHT if t == 0 and left_x < right_x else SLOPE_NONE
                grid.set_tile(rx, row_y, tile, slope=slope)

    # Cap apex if flat/gap remains at the top row
    cap_y = y_base - max_h
    cap_left = start_x + max_h - 1
    cap_right = start_x + total_w - max_h
    for cx in range(cap_left, cap_right + 1):
        if grid.in_bounds(cx, cap_y):
            grid.set_tile(cx, cap_y, tile, slope=SLOPE_NONE)

    return max(0, y_apex)


def build_platform_stairs(
    grid: Grid,
    x_start: int,
    y_start: int,
    height: int,
    *,
    direction: Literal["right", "left"] = "right",
    platform_tile: str = "wood_platform",
    opening_width: int = 3,
    hammered: bool = True,
) -> None:
    """Place diagonal platform stairs rising upward by ``height`` rows.

    Starts at ``(x_start, y_start)`` and moves upward (decreasing ``y``)
    by 1 tile per row in the chosen horizontal direction.
    When ``hammered=True``, sets the corresponding slope so Terraria renders
    a smooth continuous staircase instead of flat floating bars.
    """
    step_x = 1 if direction == "right" else -1
    stair_slope = (SLOPE_DOWN_LEFT if direction == "right" else SLOPE_DOWN_RIGHT) if hammered else SLOPE_NONE
    for i in range(height):
        tx = x_start + i * step_x
        ty = y_start - i
        if grid.in_bounds(tx, ty):
            grid.set_tile(tx, ty, platform_tile, slope=stair_slope)
            # Ensure vertical headroom above the stair
            for clear_dy in (1, 2):
                if grid.in_bounds(tx, ty - clear_dy) and i < height - 1:
                    cell = grid.get(tx, ty - clear_dy)
                    if cell.tile == platform_tile:
                        continue
                    grid.clear_tile(tx, ty - clear_dy)

    # Ensure horizontal platform opening on the top landing row
    landing_y = y_start - (height - 1)
    landing_x = x_start + (height - 1) * step_x
    for dx in range(opening_width):
        px = landing_x + dx * step_x
        if grid.in_bounds(px, landing_y):
            grid.set_tile(px, landing_y, platform_tile, slope=SLOPE_NONE)


def place_door(
    grid: Grid,
    x: int,
    y_floor: int,
    door_tile: str = "wooden_door",
) -> None:
    """Clear a 1x3 doorway above ``y_floor`` and place a closed door."""
    place_multi_tile(grid, x, y_floor, door_tile)


def place_window(
    grid: Grid,
    x: int,
    y: int,
    width: int,
    height: int,
    glass_wall: str = "glass_wall",
) -> None:
    """Set a rectangular glass background wall window."""
    grid.fill_rect_walls(x, y, width, height, glass_wall)


def place_spaced_torches(
    grid: Grid,
    x_start: int,
    x_end: int,
    y: int,
    *,
    spacing: int = 8,
    torch_tile: str = "torch",
) -> None:
    """Place torches at regular horizontal intervals along row ``y``."""
    if spacing <= 0:
        raise ValueError("Torch spacing must be positive")
    for x in range(x_start, x_end + 1, spacing):
        if grid.in_bounds(x, y) and grid.get(x, y).tile is None:
            grid.set_tile(x, y, torch_tile)
