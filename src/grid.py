"""Layered 2D grid model for Terraria blueprints.

Coordinate system:
- Origin ``(0, 0)`` is the top-left cell.
- ``x`` increases to the right (``0 <= x < width``).
- ``y`` increases downward (``0 <= y < height``), matching Terraria world coords.

Slope encoding (matches Terraria's ``SlopeType``):
- ``0``: full block (no slope)
- ``1``: sloped down-right (solid bottom-left triangle)
- ``2``: sloped down-left (solid bottom-right triangle)
- ``3``: sloped up-right (solid top-left triangle)
- ``4``: sloped up-left (solid top-right triangle)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator, Optional


SLOPE_NONE = 0
SLOPE_DOWN_RIGHT = 1  # solid triangle in bottom-left
SLOPE_DOWN_LEFT = 2   # solid triangle in bottom-right
SLOPE_UP_RIGHT = 3    # solid triangle in top-left
SLOPE_UP_LEFT = 4     # solid triangle in top-right


@dataclass
class Cell:
    """Single layered cell in a blueprint grid."""

    tile: Optional[str] = None
    wall: Optional[str] = None
    slope: int = SLOPE_NONE
    half_block: bool = False
    paint: Optional[str] = None
    coating: Optional[str] = None
    frame_x: int = 0
    frame_y: int = 0

    def is_empty(self) -> bool:
        return self.tile is None and self.wall is None

    def clear_tile(self) -> None:
        self.tile = None
        self.slope = SLOPE_NONE
        self.half_block = False
        self.frame_x = 0
        self.frame_y = 0

    def copy(self) -> "Cell":
        return Cell(
            tile=self.tile,
            wall=self.wall,
            slope=self.slope,
            half_block=self.half_block,
            paint=self.paint,
            coating=self.coating,
            frame_x=self.frame_x,
            frame_y=self.frame_y,
        )


@dataclass
class RoomMeta:
    """Metadata describing an intended habitable NPC room."""

    name: str
    x: int
    y: int
    width: int
    height: int

    @property
    def x2(self) -> int:
        return self.x + self.width - 1

    @property
    def y2(self) -> int:
        return self.y + self.height - 1


@dataclass
class Grid:
    """2D layered matrix of ``Cell`` objects representing a blueprint."""

    width: int
    height: int
    name: str = "blueprint"
    stage: str = "pre_hardmode"
    _cells: list[list[Cell]] = field(init=False, repr=False)
    rooms: list[RoomMeta] = field(default_factory=list)
    player_markers: list[tuple[int, int]] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0:
            raise ValueError(f"Grid dimensions must be positive, got {self.width}x{self.height}")
        self._cells = [[Cell() for _ in range(self.width)] for _ in range(self.height)]

    def in_bounds(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def _require_bounds(self, x: int, y: int) -> None:
        if not self.in_bounds(x, y):
            raise IndexError(f"Cell ({x}, {y}) out of bounds for grid {self.width}x{self.height}")

    def get(self, x: int, y: int) -> Cell:
        self._require_bounds(x, y)
        return self._cells[y][x]

    def set_tile(
        self,
        x: int,
        y: int,
        tile: Optional[str],
        *,
        slope: int = SLOPE_NONE,
        half_block: bool = False,
        paint: Optional[str] = None,
        coating: Optional[str] = None,
        frame_x: int = 0,
        frame_y: int = 0,
    ) -> None:
        cell = self.get(x, y)
        cell.tile = tile
        cell.slope = slope if tile is not None else SLOPE_NONE
        cell.half_block = half_block if tile is not None else False
        cell.frame_x = frame_x if tile is not None else 0
        cell.frame_y = frame_y if tile is not None else 0
        if paint is not None:
            cell.paint = paint
        if coating is not None:
            cell.coating = coating

    def set_wall(self, x: int, y: int, wall: Optional[str]) -> None:
        cell = self.get(x, y)
        cell.wall = wall

    def clear_tile(self, x: int, y: int) -> None:
        self.get(x, y).clear_tile()

    def fill_rect_tiles(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        tile: Optional[str],
        *,
        slope: int = SLOPE_NONE,
        half_block: bool = False,
    ) -> None:
        for dy in range(height):
            for dx in range(width):
                tx, ty = x + dx, y + dy
                if self.in_bounds(tx, ty):
                    self.set_tile(tx, ty, tile, slope=slope, half_block=half_block)

    def fill_rect_walls(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
        wall: Optional[str],
    ) -> None:
        for dy in range(height):
            for dx in range(width):
                tx, ty = x + dx, y + dy
                if self.in_bounds(tx, ty):
                    self.set_wall(tx, ty, wall)

    def clear_rect(self, x: int, y: int, width: int, height: int, *, walls: bool = False) -> None:
        for dy in range(height):
            for dx in range(width):
                tx, ty = x + dx, y + dy
                if self.in_bounds(tx, ty):
                    self._cells[ty][tx].clear_tile()
                    if walls:
                        self._cells[ty][tx].wall = None

    def iter_cells(self) -> Iterator[tuple[int, int, Cell]]:
        for y in range(self.height):
            row = self._cells[y]
            for x in range(self.width):
                yield x, y, row[x]

    def add_room_meta(self, name: str, x: int, y: int, width: int, height: int) -> None:
        self.rooms.append(RoomMeta(name=name, x=x, y=y, width=width, height=height))

    def add_player_marker(self, x: int, y_feet: int) -> None:
        """Register a 2x3 player silhouette with bottom-left foot at ``(x, y_feet)``."""
        self.player_markers.append((x, y_feet))
