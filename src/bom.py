"""Bill of Materials (BOM) calculator for survival farming."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from src.grid import Grid
from src.palettes import TILE_CATALOG, WALL_CATALOG


@dataclass(frozen=True)
class BomEntry:
    key: str
    item_name: str
    category: str
    count: int


def compute_bom(grid: Grid) -> list[BomEntry]:
    """Compute exact item counts from ``grid``.

    Multi-tile items are counted once via their top-left frame anchor
    (``frame_x == 0 and frame_y == 0``).
    """
    tile_counts: Counter[str] = Counter()
    wall_counts: Counter[str] = Counter()

    for _, _, cell in grid.iter_cells():
        if cell.wall is not None:
            wall_counts[cell.wall] += 1

        if cell.tile is not None:
            spec = TILE_CATALOG.get(cell.tile)
            if spec is not None and spec.size != (1, 1):
                if cell.frame_x == 0 and cell.frame_y == 0:
                    tile_counts[cell.tile] += 1
            else:
                tile_counts[cell.tile] += 1

    entries: list[BomEntry] = []
    for key, count in sorted(tile_counts.items()):
        spec = TILE_CATALOG.get(key)
        entries.append(
            BomEntry(
                key=key,
                item_name=spec.item_name if spec else key,
                category=spec.category if spec else "unknown",
                count=count,
            )
        )
    for key, count in sorted(wall_counts.items()):
        spec = WALL_CATALOG.get(key)
        entries.append(
            BomEntry(
                key=key,
                item_name=spec.item_name if spec else key,
                category="wall",
                count=count,
            )
        )

    entries.sort(key=lambda e: (e.category, -e.count, e.item_name))
    return entries


def format_bom_markdown(grid: Grid, entries: list[BomEntry]) -> str:
    """Format BOM entries as a readable Markdown table."""
    total_items = sum(e.count for e in entries)
    lines = [
        f"# Lista de Materiais (BOM) — `{grid.name}`",
        "",
        f"- **Dimensões:** {grid.width} × {grid.height} blocos",
        f"- **Estágio de progressão:** `{grid.stage}`",
        f"- **Total de peças/blocos:** {total_items}",
        "",
        "| Categoria | Material | Quantidade |",
        "|---|---|---:|",
    ]
    for e in entries:
        lines.append(f"| {e.category} | {e.item_name} | {e.count} |")
    lines.append("")
    return "\n".join(lines)


def write_bom_markdown(grid: Grid, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    entries = compute_bom(grid)
    path.write_text(format_bom_markdown(grid, entries), encoding="utf-8")
    return path
