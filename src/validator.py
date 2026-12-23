"""Deterministic Terraria gameplay & housing validator for blueprint grids."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from src.grid import Grid, RoomMeta
from src.palettes import (
    TILE_CATALOG,
    is_platform_tile,
    is_solid_tile,
    validate_palette_stage,
)


@dataclass
class ValidationIssue:
    severity: str  # "error" | "warning"
    code: str
    message: str
    location: tuple[int, int] | None = None


@dataclass
class ValidationReport:
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, code: str, message: str, location: tuple[int, int] | None = None) -> None:
        self.errors.append(ValidationIssue("error", code, message, location))

    def add_warning(self, code: str, message: str, location: tuple[int, int] | None = None) -> None:
        self.warnings.append(ValidationIssue("warning", code, message, location))

    def summary(self) -> str:
        status = "APROVADO" if self.ok else "REPROVADO"
        lines = [f"[{status}] Erros: {len(self.errors)} | Avisos: {len(self.warnings)}"]
        for issue in self.errors:
            loc = f" @ {issue.location}" if issue.location else ""
            lines.append(f"  - [ERRO:{issue.code}]{loc} {issue.message}")
        for issue in self.warnings:
            loc = f" @ {issue.location}" if issue.location else ""
            lines.append(f"  - [AVISO:{issue.code}]{loc} {issue.message}")
        return "\n".join(lines)


def _is_traversable(grid: Grid, x: int, y: int) -> bool:
    if not grid.in_bounds(x, y):
        return False
    return not is_solid_tile(grid.get(x, y).tile)


def _fits_player_2x3(grid: Grid, x_left: int, y_top: int) -> bool:
    """Return True if a 2-wide by 3-tall player box fits without hitting solid tiles."""
    for dy in range(3):
        for dx in range(2):
            if not _is_traversable(grid, x_left + dx, y_top + dy):
                return False
    return True


def _check_supports(grid: Grid, report: ValidationReport) -> None:
    for x, y, cell in grid.iter_cells():
        if cell.tile is None:
            continue
        spec = TILE_CATALOG.get(cell.tile)
        if spec is None:
            continue

        if spec.category == "torch":
            has_wall = cell.wall is not None
            has_adj_solid = any(
                grid.in_bounds(x + dx, y + dy) and is_solid_tile(grid.get(x + dx, y + dy).tile)
                for dx, dy in ((0, 1), (-1, 0), (1, 0))
            )
            if not has_wall and not has_adj_solid:
                report.add_error(
                    "FLOATING_TORCH",
                    f"Tocha flutuando sem parede ou bloco de apoio em ({x}, {y}).",
                    (x, y),
                )

        elif spec.category in ("table", "chair", "workbench", "furniture"):
            _, h = spec.size
            if cell.frame_y == (h - 1) * 18:
                below_y = y + 1
                below_tile = grid.get(x, below_y).tile if grid.in_bounds(x, below_y) else None
                supported = grid.in_bounds(x, below_y) and (
                    is_solid_tile(below_tile)
                    or is_platform_tile(below_tile)
                    or (cell.tile == "wood_beam" and below_tile == "wood_beam")
                )
                if not supported:
                    report.add_error(
                        "FLOATING_FURNITURE",
                        f"Móvel {spec.item_name} sem suporte em ({x}, {y}).",
                        (x, y),
                    )

        elif spec.category == "door":
            _, h = spec.size
            if cell.frame_y == (h - 1) * 18:
                below_y = y + 1
                if not (grid.in_bounds(x, below_y) and is_solid_tile(grid.get(x, below_y).tile)):
                    report.add_error(
                        "DOOR_NO_FLOOR",
                        f"Porta sem bloco sólido abaixo em ({x}, {y}).",
                        (x, y),
                    )
            if cell.frame_y == 0:
                above_y = y - 1
                if not (grid.in_bounds(x, above_y) and is_solid_tile(grid.get(x, above_y).tile)):
                    report.add_error(
                        "DOOR_NO_HEADER",
                        f"Porta sem bloco sólido acima em ({x}, {y}).",
                        (x, y),
                    )


def _check_room_housing(grid: Grid, room: RoomMeta, report: ValidationReport) -> None:
    area = room.width * room.height
    if area < 60:
        report.add_error(
            "ROOM_TOO_SMALL",
            f"Cômodo '{room.name}' tem área total {area} (< 60 exigido para NPC).",
            (room.x, room.y),
        )
    elif area > 750:
        report.add_error(
            "ROOM_TOO_LARGE",
            f"Cômodo '{room.name}' tem área total {area} (> 750 máximo para NPC).",
            (room.x, room.y),
        )

    missing_walls = 0
    has_light = False
    has_surface = False
    has_comfort = False
    has_entrance = False

    # Interior check (walls, light, furniture)
    for y in range(room.y + 1, room.y2):
        for x in range(room.x + 1, room.x2):
            if not grid.in_bounds(x, y):
                continue
            cell = grid.get(x, y)
            if cell.wall is None:
                missing_walls += 1
            if cell.tile is not None:
                spec = TILE_CATALOG.get(cell.tile)
                if spec is None:
                    continue
                if spec.category == "torch":
                    has_light = True
                elif spec.category in ("table", "workbench"):
                    has_surface = True
                elif spec.category == "chair":
                    has_comfort = True
                elif spec.category in ("door", "platform"):
                    has_entrance = True

    # Border check for doors/platforms
    for x in range(room.x, room.x2 + 1):
        for y in (room.y, room.y2):
            if grid.in_bounds(x, y):
                spec = TILE_CATALOG.get(grid.get(x, y).tile or "")
                if spec and spec.category in ("door", "platform"):
                    has_entrance = True
    for y in range(room.y, room.y2 + 1):
        for x in (room.x, room.x2):
            if grid.in_bounds(x, y):
                spec = TILE_CATALOG.get(grid.get(x, y).tile or "")
                if spec and spec.category in ("door", "platform"):
                    has_entrance = True

    if missing_walls > 0:
        report.add_error(
            "ROOM_OPEN_WALL",
            f"Cômodo '{room.name}' possui {missing_walls} célula(s) interna(s) sem parede de fundo.",
            (room.x, room.y),
        )
    if not has_light:
        report.add_error(
            "ROOM_NO_LIGHT",
            f"Cômodo '{room.name}' não possui fonte de luz (tocha).",
            (room.x, room.y),
        )
    if not has_surface:
        report.add_error(
            "ROOM_NO_SURFACE",
            f"Cômodo '{room.name}' não possui superfície plana (mesa ou bancada).",
            (room.x, room.y),
        )
    if not has_comfort:
        report.add_error(
            "ROOM_NO_COMFORT",
            f"Cômodo '{room.name}' não possui item de conforto (cadeira).",
            (room.x, room.y),
        )
    if not has_entrance:
        report.add_error(
            "ROOM_NO_ENTRANCE",
            f"Cômodo '{room.name}' não possui porta ou plataforma de entrada.",
            (room.x, room.y),
        )


def _check_player_markers(grid: Grid, report: ValidationReport) -> None:
    for x, y_feet in grid.player_markers:
        y_top = y_feet - 2
        if not _fits_player_2x3(grid, x, y_top):
            report.add_error(
                "PASSAGE_BLOCKED",
                f"Passagem livre mínima 2×3 bloqueada na marca do jogador (pés em ({x}, {y_feet})).",
                (x, y_feet),
            )


def _find_room_spawn(grid: Grid, room: RoomMeta) -> tuple[int, int] | None:
    """Find a valid 2x3 top-left position inside ``room``."""
    for y in range(room.y2 - 3, room.y, -1):
        for x in range(room.x + 1, room.x2 - 1):
            if _fits_player_2x3(grid, x, y):
                return (x, y)
    return None


def _check_room_connectivity(grid: Grid, report: ValidationReport) -> None:
    if len(grid.rooms) < 2:
        return

    spawns: dict[str, tuple[int, int]] = {}
    for room in grid.rooms:
        sp = _find_room_spawn(grid, room)
        if sp is None:
            report.add_error(
                "ROOM_NO_CLEARANCE",
                f"Cômodo '{room.name}' não tem espaço livre mínimo de 2×3.",
                (room.x, room.y),
            )
            return
        spawns[room.name] = sp

    start_room = grid.rooms[0]
    start = spawns[start_room.name]

    visited: set[tuple[int, int]] = {start}
    queue: deque[tuple[int, int]] = deque([start])

    while queue:
        cx, cy = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = cx + dx, cy + dy
            if (nx, ny) in visited:
                continue
            if _fits_player_2x3(grid, nx, ny):
                visited.add((nx, ny))
                queue.append((nx, ny))

    for room in grid.rooms[1:]:
        target = spawns[room.name]
        if target not in visited:
            report.add_error(
                "ROOM_UNREACHABLE",
                f"Cômodo '{room.name}' não possui passagem livre 2×3 até '{start_room.name}'.",
                (room.x, room.y),
            )


def validate_grid(grid: Grid) -> ValidationReport:
    """Run all deterministic checks on ``grid`` and return a ``ValidationReport``."""
    report = ValidationReport()

    for err in validate_palette_stage(grid):
        report.add_error("PALETTE_STAGE", err)

    _check_supports(grid, report)

    for room in grid.rooms:
        _check_room_housing(grid, room, report)

    _check_player_markers(grid, report)
    _check_room_connectivity(grid, report)

    return report
