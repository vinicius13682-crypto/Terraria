"""Inspector, reader, and validated serializer for ``.twpack`` (TerraWorld Blueprints).

Schema calibrated against ``samples/calibracao.twpack`` (``Tiny-Wooden-House.twpack``):
- Outer container: ZIP archive containing:
  - ``manifest.json`` (format=``"terraworld-data-package"``, schemaVersion=``1``, kind=``"structure"``)
  - ``structure.json`` (name, description, width, height, filters, source, placement)
  - ``payload/tiles.bin`` (``TWST`` v1 binary format, little-endian)
  - ``payload/entities.json`` (chests, signs, tileEntities, modChests, modTileEntities, modWalls, modTiles)

``payload/tiles.bin`` binary layout (little-endian):
- Header (12 bytes): ``<4sHHI``
  - ``magic``: ``b"TWST"``
  - ``version``: ``1`` (uint16)
  - ``record_size``: ``28`` (uint16)
  - ``cell_count``: ``width * height`` (uint32)
- Tile record (28 bytes each, row-major ``y=0..height-1``, ``x=0..width-1``):
  - ``0..3``   (uint32): ``x`` (relX)
  - ``4..7``   (uint32): ``y`` (relY)
  - ``8..9``   (uint16): ``tile_id`` (vanilla Terraria tile ID)
  - ``10..11`` (uint16): ``wall_id`` (vanilla Terraria wall ID; 0 = none)
  - ``12..13`` (int16):  ``frame_x`` (-1 for unframed solid tiles; 0, 18, 36... for framed/multi-tile)
  - ``14..15`` (int16):  ``frame_y`` (-1 for unframed solid tiles; 0, 18, 36... for framed/multi-tile)
  - ``16``     (uint8):  ``tile_color`` (paint)
  - ``17``     (uint8):  ``wall_color`` (paint)
  - ``18``     (uint8):  ``liquid_amount``
  - ``19``     (uint8):  ``liquid_type``
  - ``20``     (uint8):  ``wire_flags``
  - ``21``     (uint8):  ``slope`` (0=full, 1=half, 2=down-right roof face, 3=down-left roof face)
  - ``22``     (uint8):  ``active`` (1=tile present, 0=empty)
  - ``23..27`` (5 bytes): reserved / coatings / flags (0)
"""

from __future__ import annotations

import gzip
import json
import struct
import time
import zipfile
from dataclasses import asdict
from pathlib import Path
from typing import Any, Optional

from src.grid import (
    SLOPE_DOWN_LEFT,
    SLOPE_DOWN_RIGHT,
    SLOPE_NONE,
    Grid,
)
from src.palettes import TILE_CATALOG, WALL_CATALOG


DEFAULT_CALIBRATION_PATH = Path("samples/calibracao.twpack")

TWST_MAGIC = b"TWST"
TWST_VERSION = 1
TWST_RECORD_SIZE = 28
TWST_HEADER_FMT = "<4sHHI"
TWST_RECORD_FMT = "<IIHHhhBBBBBBB5s"

# Reverse lookup maps: vanilla numeric ID -> palette key
TILE_ID_TO_NAME: dict[int, str] = {spec.vanilla_id: key for key, spec in TILE_CATALOG.items()}
WALL_ID_TO_NAME: dict[int, str] = {spec.vanilla_id: key for key, spec in WALL_CATALOG.items()}

# Slope mapping calibrated directly from Tiny-Wooden-House.twpack roof:
# - Left roof edge (rising up-right, solid bottom-right triangle) -> TWST slope=3
# - Right roof edge (falling down-right, solid bottom-left triangle) -> TWST slope=2
GRID_SLOPE_TO_TWST: dict[int, int] = {
    SLOPE_NONE: 0,
    SLOPE_DOWN_RIGHT: 2,
    SLOPE_DOWN_LEFT: 3,
}
TWST_SLOPE_TO_GRID: dict[int, int] = {
    0: SLOPE_NONE,
    2: SLOPE_DOWN_RIGHT,
    3: SLOPE_DOWN_LEFT,
}


def inspect_twpack(path: str | Path) -> dict[str, Any]:
    """Detect container format and summarize structure of a ``.twpack`` file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Arquivo de calibração não encontrado: {p}")

    raw = p.read_bytes()
    info: dict[str, Any] = {
        "path": str(p),
        "size_bytes": len(raw),
        "magic_hex": raw[:16].hex(),
        "format": "unknown",
    }

    if zipfile.is_zipfile(p):
        info["format"] = "zip"
        with zipfile.ZipFile(p, "r") as zf:
            entries = []
            for zi in zf.infolist():
                entry_info: dict[str, Any] = {
                    "name": zi.filename,
                    "size": zi.file_size,
                    "compressed_size": zi.compress_size,
                }
                if zi.filename.lower().endswith(".json") and zi.file_size < 1_000_000:
                    try:
                        parsed = json.loads(zf.read(zi.filename).decode("utf-8"))
                        if isinstance(parsed, dict):
                            entry_info["json_keys"] = list(parsed.keys())
                        elif isinstance(parsed, list):
                            entry_info["json_list_len"] = len(parsed)
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        pass
                entries.append(entry_info)
            info["zip_entries"] = entries
        return info

    if raw[:2] == b"\x1f\x8b":
        info["format"] = "gzip"
        try:
            decompressed = gzip.decompress(raw)
            info["decompressed_size"] = len(decompressed)
            parsed = json.loads(decompressed.decode("utf-8"))
            info["inner_format"] = "json"
            if isinstance(parsed, dict):
                info["json_keys"] = list(parsed.keys())
        except Exception as exc:  # pragma: no cover - diagnostic only
            info["inspect_note"] = str(exc)
        return info

    try:
        parsed = json.loads(raw.decode("utf-8"))
        info["format"] = "json"
        if isinstance(parsed, dict):
            info["json_keys"] = list(parsed.keys())
        elif isinstance(parsed, list):
            info["json_list_len"] = len(parsed)
        return info
    except (UnicodeDecodeError, json.JSONDecodeError):
        pass

    info["format"] = "binary"
    return info


def _resolve_tile_name(tile_id: int) -> str:
    return TILE_ID_TO_NAME.get(tile_id, f"tile:{tile_id}")


def _resolve_wall_name(wall_id: int) -> str:
    return WALL_ID_TO_NAME.get(wall_id, f"wall:{wall_id}")


def _resolve_tile_id(tile_name: str) -> int:
    spec = TILE_CATALOG.get(tile_name)
    if spec is not None:
        return spec.vanilla_id
    if tile_name.startswith("tile:"):
        return int(tile_name.split(":", 1)[1])
    raise ValueError(f"Tile desconhecido para exportação .twpack: {tile_name!r}")


def _resolve_wall_id(wall_name: str) -> int:
    spec = WALL_CATALOG.get(wall_name)
    if spec is not None:
        return spec.vanilla_id
    if wall_name.startswith("wall:"):
        return int(wall_name.split(":", 1)[1])
    raise ValueError(f"Parede desconhecida para exportação .twpack: {wall_name!r}")


def load_twpack(path: str | Path) -> Grid:
    """Load a ``.twpack`` package into a ``Grid``, preserving raw metadata for round-trip."""
    p = Path(path)
    with zipfile.ZipFile(p, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        structure = json.loads(zf.read(manifest["files"]["structure"]).decode("utf-8"))
        entities = json.loads(zf.read(manifest["files"]["entities"]).decode("utf-8"))
        tiles_raw = zf.read(manifest["files"]["tiles"])

    magic, version, rec_size, cell_count = struct.unpack_from(TWST_HEADER_FMT, tiles_raw, 0)
    if magic != TWST_MAGIC:
        raise ValueError(f"Magic inválido em tiles.bin: {magic!r} (esperado {TWST_MAGIC!r})")
    if version != TWST_VERSION or rec_size != TWST_RECORD_SIZE:
        raise ValueError(
            f"Versão/tamanho TWST não suportado: version={version}, record_size={rec_size}"
        )

    width = int(structure["width"])
    height = int(structure["height"])
    expected_len = struct.calcsize(TWST_HEADER_FMT) + cell_count * TWST_RECORD_SIZE
    if len(tiles_raw) != expected_len:
        raise ValueError(
            f"Tamanho inesperado de tiles.bin: {len(tiles_raw)} bytes (esperado {expected_len})"
        )

    grid = Grid(width=width, height=height, name=structure.get("name", p.stem))
    grid.metadata["manifest"] = manifest
    grid.metadata["structure"] = structure
    grid.metadata["entities"] = entities

    # Keep per-cell raw tail/frame flags for exact binary round-trip fidelity
    raw_extras: dict[tuple[int, int], dict[str, Any]] = {}
    header_size = struct.calcsize(TWST_HEADER_FMT)

    for i in range(cell_count):
        off = header_size + i * TWST_RECORD_SIZE
        (
            x,
            y,
            tile_id,
            wall_id,
            frame_x,
            frame_y,
            tile_color,
            wall_color,
            liquid_amount,
            liquid_type,
            wire_flags,
            twst_slope,
            active,
            reserved,
        ) = struct.unpack_from(TWST_RECORD_FMT, tiles_raw, off)

        if not grid.in_bounds(x, y):
            continue

        if active:
            tile_name = _resolve_tile_name(tile_id)
            half_block = twst_slope == 1
            grid_slope = TWST_SLOPE_TO_GRID.get(twst_slope, SLOPE_NONE)
            grid.set_tile(
                x,
                y,
                tile_name,
                slope=grid_slope,
                half_block=half_block,
                frame_x=frame_x,
                frame_y=frame_y,
            )
            if twst_slope not in TWST_SLOPE_TO_GRID and twst_slope != 1:
                raw_extras.setdefault((x, y), {})["twst_slope"] = twst_slope

        if wall_id != 0:
            grid.set_wall(x, y, _resolve_wall_name(wall_id))

        if (
            tile_color
            or wall_color
            or liquid_amount
            or liquid_type
            or wire_flags
            or reserved != b"\x00" * 5
        ):
            raw_extras.setdefault((x, y), {}).update(
                {
                    "tile_color": tile_color,
                    "wall_color": wall_color,
                    "liquid_amount": liquid_amount,
                    "liquid_type": liquid_type,
                    "wire_flags": wire_flags,
                    "reserved": reserved,
                }
            )

    if raw_extras:
        grid.metadata["raw_extras"] = raw_extras

    return grid


def _encode_tiles_bin(grid: Grid) -> bytes:
    """Encode ``grid`` into ``TWST`` v1 binary format."""
    cell_count = grid.width * grid.height
    header = struct.pack(TWST_HEADER_FMT, TWST_MAGIC, TWST_VERSION, TWST_RECORD_SIZE, cell_count)
    chunks = [header]
    raw_extras: dict[tuple[int, int], dict[str, Any]] = grid.metadata.get("raw_extras", {})

    for y in range(grid.height):
        for x in range(grid.width):
            cell = grid.get(x, y)
            extra = raw_extras.get((x, y), {})

            if cell.tile is not None:
                active = 1
                tile_id = _resolve_tile_id(cell.tile)
                spec = TILE_CATALOG.get(cell.tile)
                is_solid_unframed = spec is not None and spec.category == "solid"
                if cell.frame_x < 0 or cell.frame_y < 0:
                    frame_x, frame_y = cell.frame_x, cell.frame_y
                elif is_solid_unframed and cell.frame_x == 0 and cell.frame_y == 0:
                    # TerraWorld stores unframed solid blocks with frame (-1, -1)
                    frame_x, frame_y = -1, -1
                else:
                    frame_x, frame_y = cell.frame_x, cell.frame_y

                if "twst_slope" in extra:
                    twst_slope = extra["twst_slope"]
                elif cell.half_block:
                    twst_slope = 1
                else:
                    twst_slope = GRID_SLOPE_TO_TWST.get(cell.slope, 0)
            else:
                active = 0
                tile_id = 0
                frame_x = -1
                frame_y = -1
                twst_slope = 0

            wall_id = _resolve_wall_id(cell.wall) if cell.wall is not None else 0

            chunks.append(
                struct.pack(
                    TWST_RECORD_FMT,
                    x,
                    y,
                    tile_id,
                    wall_id,
                    frame_x,
                    frame_y,
                    extra.get("tile_color", 0),
                    extra.get("wall_color", 0),
                    extra.get("liquid_amount", 0),
                    extra.get("liquid_type", 0),
                    extra.get("wire_flags", 0),
                    twst_slope,
                    active,
                    extra.get("reserved", b"\x00" * 5),
                )
            )

    return b"".join(chunks)


def save_twpack(
    grid: Grid,
    output_path: str | Path,
    *,
    description: Optional[str] = None,
) -> Path:
    """Serialize ``grid`` into a valid ``.twpack`` package compatible with TerraWorld Blueprints."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    manifest = dict(
        grid.metadata.get("manifest")
        or {
            "format": "terraworld-data-package",
            "schemaVersion": 1,
            "kind": "structure",
            "name": grid.name,
            "createdAt": int(time.time() * 1000),
            "files": {
                "structure": "structure.json",
                "tiles": "payload/tiles.bin",
                "entities": "payload/entities.json",
            },
        }
    )

    structure = dict(
        grid.metadata.get("structure")
        or {
            "name": grid.name,
            "description": description or f"Generated blueprint ({grid.width}x{grid.height}, {grid.stage}).",
            "width": grid.width,
            "height": grid.height,
            "filters": {
                "tiles": True,
                "walls": True,
                "liquids": True,
                "entities": True,
                "wires": True,
                "coatings": True,
            },
            "source": "clipboard",
            "placement": {
                "anchor": "top-left",
                "collision": "replace",
            },
        }
    )
    structure["width"] = grid.width
    structure["height"] = grid.height
    if description is not None:
        structure["description"] = description

    entities = grid.metadata.get("entities") or {
        "chests": [],
        "signs": [],
        "tileEntities": [],
        "modChests": [],
        "modTileEntities": [],
        "modWalls": [],
        "modTiles": [],
    }

    tiles_bin = _encode_tiles_bin(grid)

    def _dump(obj: Any) -> bytes:
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as zf:
        zf.writestr("manifest.json", _dump(manifest))
        zf.writestr("structure.json", _dump(structure))
        zf.writestr("payload/tiles.bin", tiles_bin)
        zf.writestr("payload/entities.json", _dump(entities))

    return path


def export_grid_debug_json(grid: Grid, output_path: str | Path) -> Path:
    """Serialize the internal ``Grid`` to a readable JSON snapshot for inspection."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cells = []
    for x, y, cell in grid.iter_cells():
        if not cell.is_empty():
            row = asdict(cell)
            row["x"] = x
            row["y"] = y
            cells.append(row)
    payload = {
        "name": grid.name,
        "stage": grid.stage,
        "width": grid.width,
        "height": grid.height,
        "rooms": [asdict(r) for r in grid.rooms],
        "player_markers": grid.player_markers,
        "cells": cells,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return path
