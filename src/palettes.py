"""Closed survival material palettes for Terraria vanilla progression stages.

Stages are cumulative:
- ``pre_boss``: materials gatherable immediately at world start.
- ``pre_hardmode``: includes ``pre_boss`` plus materials unlocked pre-WoF.
- ``hardmode``: includes ``pre_hardmode`` plus Hardmode vanilla materials.

Note: Numeric vanilla tile/wall IDs follow Terraria 1.4.x standards and will be
cross-checked against ``samples/calibracao.twpack`` once calibrated in Phase 1.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

from src.grid import Grid

Stage = Literal["pre_boss", "pre_hardmode", "hardmode"]
Category = Literal[
    "solid",
    "platform",
    "door",
    "torch",
    "table",
    "chair",
    "workbench",
    "wall",
    "furniture",
]


@dataclass(frozen=True)
class MaterialSpec:
    """Metadata for a single vanilla tile or wall material."""

    name: str
    item_name: str
    vanilla_id: int
    category: Category
    stage: Stage
    size: tuple[int, int] = (1, 1)  # (width, height) in tiles for multi-tile items
    color: tuple[int, int, int] = (180, 180, 180)
    is_wall: bool = False
    solid: bool = True  # blocks player movement (False for torches, doors-open, furniture, walls)


# --- Tile Catalog (Vanilla) ---
TILE_CATALOG: dict[str, MaterialSpec] = {
    # pre_boss
    "wood": MaterialSpec("wood", "Wood", 30, "solid", "pre_boss", color=(156, 108, 66)),
    "dirt": MaterialSpec("dirt", "Dirt Block", 0, "solid", "pre_boss", color=(132, 92, 62)),
    "stone": MaterialSpec("stone", "Stone Block", 1, "solid", "pre_boss", color=(122, 126, 134)),
    "gray_brick": MaterialSpec("gray_brick", "Gray Brick", 38, "solid", "pre_boss", color=(146, 152, 162)),
    "clay": MaterialSpec("clay", "Clay Block", 40, "solid", "pre_boss", color=(166, 98, 72)),
    "wood_platform": MaterialSpec(
        "wood_platform", "Wood Platform", 19, "platform", "pre_boss",
        color=(188, 136, 86), solid=False,
    ),
    "wooden_door": MaterialSpec(
        "wooden_door", "Wooden Door", 10, "door", "pre_boss",
        size=(1, 3), color=(110, 68, 36), solid=False,
    ),
    "torch": MaterialSpec(
        "torch", "Torch", 4, "torch", "pre_boss",
        size=(1, 1), color=(255, 200, 60), solid=False,
    ),
    "work_bench": MaterialSpec(
        "work_bench", "Work Bench", 18, "workbench", "pre_boss",
        size=(2, 1), color=(142, 92, 48), solid=False,
    ),
    "wooden_table": MaterialSpec(
        "wooden_table", "Wooden Table", 14, "table", "pre_boss",
        size=(3, 2), color=(164, 110, 62), solid=False,
    ),
    "wooden_chair": MaterialSpec(
        "wooden_chair", "Wooden Chair", 15, "chair", "pre_boss",
        size=(1, 2), color=(176, 118, 66), solid=False,
    ),
    "glass": MaterialSpec("glass", "Glass", 54, "solid", "pre_boss", color=(168, 224, 240)),
    "boreal_wood": MaterialSpec("boreal_wood", "Boreal Wood", 321, "solid", "pre_boss", color=(122, 94, 72)),
    "rich_mahogany": MaterialSpec("rich_mahogany", "Rich Mahogany", 157, "solid", "pre_boss", color=(138, 72, 62)),
    "red_brick": MaterialSpec("red_brick", "Red Brick", 39, "solid", "pre_boss", color=(158, 74, 62)),
    "mudstone_brick": MaterialSpec("mudstone_brick", "Mudstone Brick", 118, "solid", "pre_boss", color=(136, 98, 92)),
    "living_wood": MaterialSpec("living_wood", "Living Wood", 191, "solid", "pre_boss", color=(102, 66, 40)),
    "living_leaf": MaterialSpec("living_leaf", "Leaf Block", 192, "solid", "pre_boss", color=(48, 134, 58)),
    "wood_beam": MaterialSpec(
        "wood_beam", "Wooden Beam", 124, "furniture", "pre_boss",
        size=(1, 1), color=(112, 76, 46), solid=False,
    ),
    # pre_hardmode
    "stone_slab": MaterialSpec("stone_slab", "Stone Slab", 311, "solid", "pre_hardmode", color=(132, 136, 144)),
    "obsidian_brick": MaterialSpec("obsidian_brick", "Obsidian Brick", 75, "solid", "pre_hardmode", color=(78, 68, 102)),
    "dynasty_wood": MaterialSpec("dynasty_wood", "Dynasty Wood", 313, "solid", "pre_hardmode", color=(148, 86, 56)),
    "blue_dynasty_shingles": MaterialSpec(
        "blue_dynasty_shingles", "Blue Dynasty Shingles", 312, "solid", "pre_hardmode", color=(52, 104, 148),
    ),
    "red_dynasty_shingles": MaterialSpec(
        "red_dynasty_shingles", "Red Dynasty Shingles", 314, "solid", "pre_hardmode", color=(164, 58, 52),
    ),
    "blue_brick": MaterialSpec("blue_brick", "Blue Brick", 41, "solid", "pre_hardmode", color=(64, 86, 128)),
    "furnace": MaterialSpec(
        "furnace", "Furnace", 17, "furniture", "pre_hardmode",
        size=(3, 2), color=(112, 112, 120), solid=False,
    ),
    "iron_anvil": MaterialSpec(
        "iron_anvil", "Iron Anvil", 16, "furniture", "pre_hardmode",
        size=(2, 1), color=(96, 102, 110), solid=False,
    ),
    # hardmode
    "pearlwood": MaterialSpec("pearlwood", "Pearlwood", 159, "solid", "hardmode", color=(196, 184, 168)),
    "crystal_block": MaterialSpec("crystal_block", "Crystal Block", 409, "solid", "hardmode", color=(216, 122, 224)),
    "cobalt_brick": MaterialSpec("cobalt_brick", "Cobalt Brick", 121, "solid", "hardmode", color=(58, 116, 198)),
    "mythril_brick": MaterialSpec("mythril_brick", "Mythril Brick", 122, "solid", "hardmode", color=(88, 186, 158)),
}

# --- Wall Catalog (Vanilla) ---
WALL_CATALOG: dict[str, MaterialSpec] = {
    # pre_boss
    "wood_wall": MaterialSpec(
        "wood_wall", "Wood Wall", 4, "wall", "pre_boss",
        color=(96, 68, 44), is_wall=True, solid=False,
    ),
    "stone_wall": MaterialSpec(
        "stone_wall", "Stone Wall", 1, "wall", "pre_boss",
        color=(78, 80, 88), is_wall=True, solid=False,
    ),
    "gray_brick_wall": MaterialSpec(
        "gray_brick_wall", "Gray Brick Wall", 5, "wall", "pre_boss",
        color=(92, 96, 106), is_wall=True, solid=False,
    ),
    "red_brick_wall": MaterialSpec(
        "red_brick_wall", "Red Brick Wall", 6, "wall", "pre_boss",
        color=(102, 50, 44), is_wall=True, solid=False,
    ),
    "glass_wall": MaterialSpec(
        "glass_wall", "Glass Wall", 21, "wall", "pre_boss",
        color=(142, 198, 224), is_wall=True, solid=False,
    ),
    "plank_wall": MaterialSpec(
        "plank_wall", "Planked Wall", 27, "wall", "pre_boss",
        color=(112, 86, 64), is_wall=True, solid=False,
    ),
    "boreal_wood_wall": MaterialSpec(
        "boreal_wood_wall", "Boreal Wood Wall", 150, "wall", "pre_boss",
        color=(82, 62, 48), is_wall=True, solid=False,
    ),
    "living_wood_wall": MaterialSpec(
        "living_wood_wall", "Living Wood Wall", 78, "wall", "pre_boss",
        color=(68, 44, 28), is_wall=True, solid=False,
    ),
    "living_leaf_wall": MaterialSpec(
        "living_leaf_wall", "Living Leaf Wall", 60, "wall", "pre_boss",
        color=(32, 94, 42), is_wall=True, solid=False,
    ),
    "wood_fence": MaterialSpec(
        "wood_fence", "Wooden Fence", 106, "wall", "pre_boss",
        color=(128, 90, 56), is_wall=True, solid=False,
    ),
    # pre_hardmode
    "stone_slab_wall": MaterialSpec(
        "stone_slab_wall", "Stone Slab Wall", 145, "wall", "pre_hardmode",
        color=(84, 88, 96), is_wall=True, solid=False,
    ),
    "obsidian_brick_wall": MaterialSpec(
        "obsidian_brick_wall", "Obsidian Brick Wall", 20, "wall", "pre_hardmode",
        color=(52, 44, 68), is_wall=True, solid=False,
    ),
    "white_dynasty_wall": MaterialSpec(
        "white_dynasty_wall", "White Dynasty Wall", 142, "wall", "pre_hardmode",
        color=(214, 206, 190), is_wall=True, solid=False,
    ),
    # hardmode
    "pearlwood_wall": MaterialSpec(
        "pearlwood_wall", "Pearlwood Wall", 43, "wall", "hardmode",
        color=(142, 132, 118), is_wall=True, solid=False,
    ),
    "crystal_block_wall": MaterialSpec(
        "crystal_block_wall", "Crystal Block Wall", 181, "wall", "hardmode",
        color=(152, 80, 162), is_wall=True, solid=False,
    ),
}

STAGE_ORDER: dict[Stage, int] = {
    "pre_boss": 0,
    "pre_hardmode": 1,
    "hardmode": 2,
}


def get_tile_spec(name: str) -> Optional[MaterialSpec]:
    return TILE_CATALOG.get(name)


def get_wall_spec(name: str) -> Optional[MaterialSpec]:
    return WALL_CATALOG.get(name)


def is_solid_tile(name: Optional[str]) -> bool:
    if name is None:
        return False
    spec = TILE_CATALOG.get(name)
    return bool(spec and spec.solid)


def is_platform_tile(name: Optional[str]) -> bool:
    if name is None:
        return False
    spec = TILE_CATALOG.get(name)
    return bool(spec and spec.category == "platform")


def is_stage_allowed(material_stage: Stage, target_stage: Stage) -> bool:
    return STAGE_ORDER[material_stage] <= STAGE_ORDER[target_stage]


def validate_palette_stage(grid: Grid, stage: Optional[Stage] = None) -> list[str]:
    """Return a list of error strings for any tile/wall disallowed in ``stage``."""
    target: Stage = stage or grid.stage  # type: ignore[assignment]
    if target not in STAGE_ORDER:
        return [f"Estágio de progressão desconhecido: {target!r}"]

    errors: list[str] = []
    seen_tiles: set[str] = set()
    seen_walls: set[str] = set()

    for x, y, cell in grid.iter_cells():
        if cell.tile is not None and cell.tile not in seen_tiles:
            seen_tiles.add(cell.tile)
            spec = TILE_CATALOG.get(cell.tile)
            if spec is None:
                errors.append(f"Tile desconhecido/não-vanilla: {cell.tile!r} (ex.: ({x}, {y}))")
            elif not is_stage_allowed(spec.stage, target):
                errors.append(
                    f"Tile {cell.tile!r} ({spec.stage}) não é permitido no estágio {target!r}"
                )
        if cell.wall is not None and cell.wall not in seen_walls:
            seen_walls.add(cell.wall)
            spec = WALL_CATALOG.get(cell.wall)
            if spec is None:
                errors.append(f"Parede desconhecida/não-vanilla: {cell.wall!r} (ex.: ({x}, {y}))")
            elif not is_stage_allowed(spec.stage, target):
                errors.append(
                    f"Parede {cell.wall!r} ({spec.stage}) não é permitida no estágio {target!r}"
                )
    return errors
