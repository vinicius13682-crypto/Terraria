"""PNG preview renderer for visual self-verification of Terraria blueprints."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from src.grid import (
    SLOPE_DOWN_LEFT,
    SLOPE_DOWN_RIGHT,
    SLOPE_UP_LEFT,
    SLOPE_UP_RIGHT,
    Grid,
)
from src.palettes import TILE_CATALOG, WALL_CATALOG


BG_COLOR = (26, 32, 46, 255)
GRID_LINE_COLOR = (44, 52, 70, 255)
LEGEND_BG_COLOR = (18, 22, 32, 255)
TEXT_COLOR = (226, 232, 240, 255)


def _draw_slope_polygon(
    draw: ImageDraw.ImageDraw,
    x0: int,
    y0: int,
    s: int,
    slope: int,
    fill: tuple[int, int, int, int],
) -> None:
    x1, y1 = x0 + s - 1, y0 + s - 1
    if slope == SLOPE_DOWN_RIGHT:
        pts = [(x0, y0), (x1, y1), (x0, y1)]
    elif slope == SLOPE_DOWN_LEFT:
        pts = [(x1, y0), (x1, y1), (x0, y1)]
    elif slope == SLOPE_UP_RIGHT:
        pts = [(x0, y0), (x1, y0), (x0, y1)]
    elif slope == SLOPE_UP_LEFT:
        pts = [(x0, y0), (x1, y0), (x1, y1)]
    else:
        draw.rectangle([x0, y0, x1, y1], fill=fill)
        return
    draw.polygon(pts, fill=fill)


def render_preview(
    grid: Grid,
    output_path: str | Path,
    *,
    cell_size: int = 16,
    show_grid: bool = True,
    show_players: bool = True,
    show_legend: bool = True,
) -> Path:
    """Render ``grid`` to a PNG preview with layered colors, slopes, and 2x3 player silhouettes."""
    s = cell_size
    legend_h = 56 if show_legend else 0
    img_w = grid.width * s
    img_h = grid.height * s + legend_h

    img = Image.new("RGBA", (img_w, img_h), BG_COLOR)
    draw = ImageDraw.Draw(img, "RGBA")

    # 1. Background walls
    for x, y, cell in grid.iter_cells():
        if cell.wall is None:
            continue
        spec = WALL_CATALOG.get(cell.wall)
        rgb = spec.color if spec else (80, 80, 96)
        x0, y0 = x * s, y * s
        if cell.wall == "wood_fence":
            # Crisp wooden picket bars + cross rail
            mid_y = y0 + s // 2
            draw.rectangle([x0, mid_y - 1, x0 + s - 1, mid_y + 1], fill=(*rgb, 240))
            for px in (x0 + max(1, s // 5), x0 + s - max(2, s // 5) - 2):
                draw.rectangle([px, y0 + 1, px + 2, y0 + s - 1], fill=(*rgb, 255))
            continue
        alpha = 190 if cell.wall == "glass_wall" else 235
        draw.rectangle([x0, y0, x0 + s - 1, y0 + s - 1], fill=(*rgb, alpha))
        if cell.wall == "glass_wall":
            draw.line([x0 + 2, y0 + s - 3, x0 + s - 3, y0 + 2], fill=(230, 248, 255, 180), width=1)

    # 2. Tiles (solids, slopes, platforms, doors, furniture, torches)
    for x, y, cell in grid.iter_cells():
        if cell.tile is None:
            continue
        spec = TILE_CATALOG.get(cell.tile)
        rgb = spec.color if spec else (200, 120, 200)
        cat = spec.category if spec else "solid"
        x0, y0 = x * s, y * s
        x1, y1 = x0 + s - 1, y0 + s - 1

        if cat == "solid":
            if cell.half_block:
                draw.rectangle([x0, y0 + s // 2, x1, y1], fill=(*rgb, 255))
            else:
                _draw_slope_polygon(draw, x0, y0, s, cell.slope, (*rgb, 255))
                if cell.slope == 0:
                    draw.rectangle([x0, y0, x1, y1], outline=(0, 0, 0, 55))

        elif cat == "platform":
            bar_h = max(4, s // 3 + 1)
            if cell.slope == SLOPE_DOWN_LEFT:
                # Rising up-right diagonal hammered stair (/) — meets adjacent corners seamlessly
                pts = [(x0, y1), (x1 - bar_h + 1, y0), (x1 + 1, y0), (x1 + 1, y0 + bar_h), (x0 + bar_h, y1 + 1), (x0, y1 + 1)]
                draw.polygon(pts, fill=(*rgb, 255))
                draw.line([x0, y1, x1, y0], fill=(242, 206, 152, 235), width=2)
                draw.line([x0 + bar_h, y1, x1, y0 + bar_h], fill=(40, 26, 14, 190), width=1)
            elif cell.slope == SLOPE_DOWN_RIGHT:
                # Rising up-left diagonal hammered stair (\) — meets adjacent corners seamlessly
                pts = [(x0, y0), (x0 + bar_h, y0), (x1 + 1, y1 + 1), (x1 - bar_h + 1, y1 + 1), (x0, y0 + bar_h), (x0, y0)]
                draw.polygon(pts, fill=(*rgb, 255))
                draw.line([x0, y0, x1, y1], fill=(242, 206, 152, 235), width=2)
                draw.line([x0, y0 + bar_h, x1 - bar_h, y1], fill=(40, 26, 14, 190), width=1)
            else:
                draw.rectangle([x0, y0, x1, y0 + bar_h - 1], fill=(*rgb, 255))
                draw.line([x0, y0 + bar_h - 1, x1, y0 + bar_h - 1], fill=(40, 26, 14, 180), width=1)

        elif cat == "door":
            pad = max(2, s // 5)
            draw.rectangle([x0 + pad, y0, x1 - pad, y1], fill=(*rgb, 255), outline=(62, 36, 18, 255))
            if cell.frame_y == 18:
                draw.ellipse([x1 - pad - 4, y0 + s // 2 - 1, x1 - pad - 1, y0 + s // 2 + 2], fill=(245, 208, 70, 255))

        elif cat == "torch":
            cx, cy = x0 + s // 2, y0 + s // 2
            # Glow halo
            r_halo = max(6, int(s * 0.9))
            draw.ellipse([cx - r_halo, cy - r_halo, cx + r_halo, cy + r_halo], fill=(255, 196, 56, 55))
            # Stick
            draw.rectangle([cx - 1, cy, cx + 1, y1 - 1], fill=(116, 76, 38, 255))
            # Flame
            draw.ellipse([cx - 3, cy - 5, cx + 3, cy + 1], fill=(255, 212, 64, 255))
            draw.ellipse([cx - 2, cy - 3, cx + 2, cy], fill=(255, 250, 190, 255))

        elif cat in ("table", "chair", "workbench", "furniture"):
            draw.rectangle([x0 + 1, y0 + 1, x1 - 1, y1 - 1], fill=(*rgb, 235), outline=(30, 20, 12, 200))

    # 3. Subtle grid overlay
    if show_grid and s >= 8:
        for gx in range(grid.width + 1):
            px = gx * s
            draw.line([px, 0, px, grid.height * s], fill=GRID_LINE_COLOR, width=1)
        for gy in range(grid.height + 1):
            py = gy * s
            draw.line([0, py, img_w, py], fill=GRID_LINE_COLOR, width=1)

    # 4. 2x3 player silhouettes
    if show_players:
        for px, y_feet in grid.player_markers:
            x0 = px * s + 1
            y0 = (y_feet - 2) * s + 1
            x1 = (px + 2) * s - 2
            y1 = (y_feet + 1) * s - 2
            draw.rectangle([x0, y0, x1, y1], fill=(56, 189, 248, 95), outline=(224, 242, 254, 230), width=2)
            # Head hint
            draw.ellipse([x0 + s // 2, y0 + 2, x1 - s // 2, y0 + s - 2], fill=(224, 242, 254, 180))

    # 5. Legend bar
    if show_legend:
        ly = grid.height * s
        draw.rectangle([0, ly, img_w, img_h], fill=LEGEND_BG_COLOR)
        items = [
            ((156, 108, 66), "Bloco"),
            ((96, 68, 44), "Parede"),
            ((142, 198, 224), "Janela"),
            ((188, 136, 86), "Plataforma"),
            ((110, 68, 36), "Porta"),
            ((255, 200, 60), "Tocha"),
            ((56, 189, 248), "Player 2x3"),
        ]
        lx = 10
        row_y = ly + 10
        for color, label in items:
            if lx + 85 > img_w:
                lx = 10
                row_y += 22
            draw.rectangle([lx, row_y + 2, lx + 12, row_y + 14], fill=(*color, 255), outline=(255, 255, 255, 100))
            draw.text((lx + 16, row_y + 1), label, fill=TEXT_COLOR)
            lx += max(74, 28 + len(label) * 6)

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path, format="PNG")
    return path
