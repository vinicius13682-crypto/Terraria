"""Generate a standalone interactive HTML viewer for ``.twpack`` blueprints.

Works completely offline in any Linux/Windows/macOS browser and also supports
dragging & dropping any local ``.twpack`` file (parses ZIP + TWST v1 binary
client-side using JavaScript).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.palettes import TILE_CATALOG, WALL_CATALOG
from src.twpack_codec import load_twpack


def _build_catalog_js() -> tuple[dict[int, dict], dict[int, dict]]:
    tiles: dict[int, dict] = {
        21: {"name": "Chest", "cat": "furniture", "color": [178, 124, 54], "size": [2, 2]},
    }
    for spec in TILE_CATALOG.values():
        tiles[spec.vanilla_id] = {
            "name": spec.item_name,
            "cat": spec.category,
            "color": list(spec.color),
            "size": list(spec.size),
        }
    walls: dict[int, dict] = {}
    for spec in WALL_CATALOG.values():
        walls[spec.vanilla_id] = {
            "name": spec.item_name,
            "color": list(spec.color),
        }
    return tiles, walls


def _serialize_twpack(path: Path, markers: list[list[int]] | None = None) -> dict:
    grid = load_twpack(path)
    cells = []
    for x, y, c in grid.iter_cells():
        if c.tile is None and c.wall is None:
            continue
        t_id = None
        if c.tile is not None:
            spec = TILE_CATALOG.get(c.tile)
            t_id = spec.vanilla_id if spec else int(c.tile.split(":")[1])
        w_id = None
        if c.wall is not None:
            spec = WALL_CATALOG.get(c.wall)
            w_id = spec.vanilla_id if spec else int(c.wall.split(":")[1])
        cells.append([x, y, t_id, w_id, c.slope, 1 if c.half_block else 0, c.frame_x, c.frame_y])

    return {
        "name": grid.name,
        "source": str(path.name),
        "width": grid.width,
        "height": grid.height,
        "markers": markers or [],
        "cells": cells,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Visualizador .twpack — Terraria</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-4">
  <div class="max-w-6xl mx-auto space-y-4">
    <!-- Header -->
    <header class="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-[var(--border)]">
      <div>
        <h1 class="text-lg font-semibold leading-tight">Visualizador Interativo <code class="text-[var(--code-foreground)]">.twpack</code></h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Inspecione camadas, rampas, paredes, escala 2×3 e lista de materiais (BOM) antes de abrir o Terraria.</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <select id="bpSelect" class="text-xs px-2.5 py-1.5 rounded-md bg-[var(--card)] border border-[var(--border)] text-[var(--foreground)]"></select>
        <label class="text-xs px-3 py-1.5 rounded-md bg-[var(--primary)] text-[var(--primary-foreground)] font-medium cursor-pointer hover:opacity-90 transition">
          Abrir .twpack
          <input id="fileInput" type="file" accept=".twpack,.zip" class="hidden" />
        </label>
      </div>
    </header>

    <!-- Controls Bar -->
    <div class="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-[var(--card)] border border-[var(--border)] text-xs">
      <div class="flex flex-wrap items-center gap-x-4 gap-y-2">
        <label class="flex items-center gap-1.5 cursor-pointer"><input id="chkWalls" type="checkbox" checked class="accent-[var(--primary)]" /> Paredes</label>
        <label class="flex items-center gap-1.5 cursor-pointer"><input id="chkBlocks" type="checkbox" checked class="accent-[var(--primary)]" /> Blocos</label>
        <label class="flex items-center gap-1.5 cursor-pointer"><input id="chkFurn" type="checkbox" checked class="accent-[var(--primary)]" /> Portas / Móveis / Tochas</label>
        <label class="flex items-center gap-1.5 cursor-pointer"><input id="chkGrid" type="checkbox" checked class="accent-[var(--primary)]" /> Grade</label>
        <label class="flex items-center gap-1.5 cursor-pointer"><input id="chkPlayer" type="checkbox" checked class="accent-[var(--primary)]" /> Player 2×3</label>
      </div>
      <div class="flex items-center gap-2">
        <span class="text-[var(--muted-foreground)]">Zoom</span>
        <input id="zoomRange" type="range" min="10" max="36" value="20" class="w-24 accent-[var(--primary)]" />
        <span id="zoomLabel" class="font-mono tabular-nums w-9 text-right">20px</span>
      </div>
    </div>

    <!-- Main Content -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-4 items-start">
      <!-- Canvas Panel -->
      <div id="dropZone" class="lg:col-span-2 rounded-lg bg-[var(--card)] border border-[var(--border)] overflow-hidden">
        <div class="flex flex-wrap items-center justify-between gap-2 px-3 py-2 border-b border-[var(--border)] text-xs">
          <div class="flex items-center gap-2 min-w-0">
            <span id="bpTitle" class="font-medium truncate"></span>
            <span id="bpDims" class="px-1.5 py-0.5 rounded bg-[var(--secondary)] text-[var(--secondary-foreground)] font-mono tabular-nums"></span>
          </div>
          <div id="hoverInfo" class="font-mono text-[var(--muted-foreground)] truncate">Passe o mouse sobre a grade</div>
        </div>
        <div class="overflow-auto p-3 flex justify-center">
          <canvas id="canvas" class="rounded border border-[var(--border)] max-w-none"></canvas>
        </div>
        <div class="px-3 py-2 border-t border-[var(--border)] flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--muted-foreground)]">
          <span>Dica: arraste qualquer arquivo <code>.twpack</code> para cá para inspecionar.</span>
          <span id="statusMsg"></span>
        </div>
      </div>

      <!-- Side Info / BOM -->
      <aside class="rounded-lg bg-[var(--card)] border border-[var(--border)] overflow-hidden">
        <div class="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
          <h2 class="text-xs font-semibold uppercase tracking-wide text-[var(--muted-foreground)]">Lista de Materiais (BOM)</h2>
          <span id="bomTotal" class="text-xs font-mono tabular-nums text-[var(--muted-foreground)]"></span>
        </div>
        <div id="bomBody" class="divide-y divide-[var(--border)] text-xs max-h-[520px] overflow-y-auto"></div>
      </aside>
    </div>

    <!-- Legend -->
    <div class="flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-[var(--muted-foreground)] pt-1">
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#9c6c42"></span> Madeira / Bloco</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#60442c"></span> Parede</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#8ec6e0"></span> Janela</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#bc8856"></span> Plataforma</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#6e4424"></span> Porta</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#ffc83c"></span> Tocha</span>
      <span class="flex items-center gap-1.5"><span class="w-3 h-3 rounded-sm inline-block" style="background:#38bdf8"></span> Silhueta Player 2×3</span>
    </div>
  </div>

  <script>
    const TILE_CATALOG = __TILE_CATALOG__;
    const WALL_CATALOG = __WALL_CATALOG__;
    const BLUEPRINTS = __BLUEPRINTS__;

    let currentKey = Object.keys(BLUEPRINTS)[0];
    let currentBP = BLUEPRINTS[currentKey];
    let cellMap = new Map();
    let hoveredCell = null;

    const canvas = document.getElementById('canvas');
    const ctx = canvas.getContext('2d');
    const bpSelect = document.getElementById('bpSelect');
    const zoomRange = document.getElementById('zoomRange');
    const zoomLabel = document.getElementById('zoomLabel');
    const hoverInfo = document.getElementById('hoverInfo');
    const bpTitle = document.getElementById('bpTitle');
    const bpDims = document.getElementById('bpDims');
    const bomBody = document.getElementById('bomBody');
    const bomTotal = document.getElementById('bomTotal');
    const statusMsg = document.getElementById('statusMsg');

    const chkWalls = document.getElementById('chkWalls');
    const chkBlocks = document.getElementById('chkBlocks');
    const chkFurn = document.getElementById('chkFurn');
    const chkGrid = document.getElementById('chkGrid');
    const chkPlayer = document.getElementById('chkPlayer');

    function populateSelect() {
      bpSelect.innerHTML = '';
      for (const [key, bp] of Object.entries(BLUEPRINTS)) {
        const opt = document.createElement('option');
        opt.value = key;
        opt.textContent = `${bp.name} (${bp.width}×${bp.height})`;
        if (key === currentKey) opt.selected = true;
        bpSelect.appendChild(opt);
      }
    }

    function rgbStr(rgb, a = 1) {
      return `rgba(${rgb[0]},${rgb[1]},${rgb[2]},${a})`;
    }

    function getTileInfo(id) {
      return TILE_CATALOG[id] || { name: `Tile #${id}`, cat: 'solid', color: [180, 120, 180], size: [1, 1] };
    }

    function getWallInfo(id) {
      return WALL_CATALOG[id] || { name: `Wall #${id}`, color: [90, 90, 108] };
    }

    function loadBP(key) {
      currentKey = key;
      currentBP = BLUEPRINTS[key];
      cellMap = new Map();
      for (const c of currentBP.cells) {
        cellMap.set(`${c[0]},${c[1]}`, c);
      }
      bpTitle.textContent = currentBP.name;
      bpDims.textContent = `${currentBP.width} × ${currentBP.height}`;
      renderBOM();
      draw();
    }

    function renderBOM() {
      const tileCounts = new Map();
      const wallCounts = new Map();
      for (const [, , tId, wId, , , fx, fy] of currentBP.cells) {
        if (wId !== null) wallCounts.set(wId, (wallCounts.get(wId) || 0) + 1);
        if (tId !== null) {
          const info = getTileInfo(tId);
          const multi = info.size && (info.size[0] !== 1 || info.size[1] !== 1);
          if (!multi || (fx === 0 && fy === 0)) {
            tileCounts.set(tId, (tileCounts.get(tId) || 0) + 1);
          }
        }
      }
      const rows = [];
      for (const [id, count] of tileCounts.entries()) {
        const info = getTileInfo(id);
        rows.push({ name: info.name, cat: info.cat, count, color: info.color });
      }
      for (const [id, count] of wallCounts.entries()) {
        const info = getWallInfo(id);
        rows.push({ name: info.name, cat: 'wall', count, color: info.color });
      }
      rows.sort((a, b) => a.cat.localeCompare(b.cat) || b.count - a.count);
      const total = rows.reduce((s, r) => s + r.count, 0);
      bomTotal.textContent = `${total} itens`;
      bomBody.innerHTML = rows.map(r => `
        <div class="flex items-center justify-between gap-2 px-3 py-1.5">
          <div class="flex items-center gap-2 min-w-0">
            <span class="w-3 h-3 rounded-sm shrink-0 border border-black/20" style="background:${rgbStr(r.color)}"></span>
            <span class="truncate">${r.name}</span>
          </div>
          <span class="font-mono tabular-nums font-medium shrink-0">${r.count}</span>
        </div>
      `).join('');
    }

    function draw() {
      const s = parseInt(zoomRange.value, 10);
      zoomLabel.textContent = `${s}px`;
      const isLight = document.documentElement.classList.contains('light');
      const w = currentBP.width;
      const h = currentBP.height;
      canvas.width = w * s;
      canvas.height = h * s;

      // Sky background
      ctx.fillStyle = isLight ? '#dbe7f3' : '#1a202e';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      // 1. Walls
      if (chkWalls.checked) {
        for (const [x, y, , wId] of currentBP.cells) {
          if (wId === null) continue;
          const info = getWallInfo(wId);
          const x0 = x * s, y0 = y * s;
          ctx.fillStyle = rgbStr(info.color, wId === 21 ? 0.72 : 0.92);
          ctx.fillRect(x0, y0, s, s);
          if (wId === 21) {
            ctx.strokeStyle = 'rgba(235,248,255,0.75)';
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(x0 + 2, y0 + s - 2);
            ctx.lineTo(x0 + s - 2, y0 + 2);
            ctx.stroke();
          }
        }
      }

      // 2. Solid blocks & slopes
      if (chkBlocks.checked) {
        for (const [x, y, tId, , slope, half] of currentBP.cells) {
          if (tId === null) continue;
          const info = getTileInfo(tId);
          if (info.cat !== 'solid') continue;
          const x0 = x * s, y0 = y * s;
          ctx.fillStyle = rgbStr(info.color);
          if (half) {
            ctx.fillRect(x0, y0 + s / 2, s, s / 2);
          } else if (slope === 1) {
            ctx.beginPath();
            ctx.moveTo(x0, y0);
            ctx.lineTo(x0 + s, y0 + s);
            ctx.lineTo(x0, y0 + s);
            ctx.closePath();
            ctx.fill();
          } else if (slope === 2) {
            ctx.beginPath();
            ctx.moveTo(x0 + s, y0);
            ctx.lineTo(x0 + s, y0 + s);
            ctx.lineTo(x0, y0 + s);
            ctx.closePath();
            ctx.fill();
          } else if (slope === 3) {
            ctx.beginPath();
            ctx.moveTo(x0, y0);
            ctx.lineTo(x0 + s, y0);
            ctx.lineTo(x0, y0 + s);
            ctx.closePath();
            ctx.fill();
          } else if (slope === 4) {
            ctx.beginPath();
            ctx.moveTo(x0, y0);
            ctx.lineTo(x0 + s, y0);
            ctx.lineTo(x0 + s, y0 + s);
            ctx.closePath();
            ctx.fill();
          } else {
            ctx.fillRect(x0, y0, s, s);
            ctx.strokeStyle = 'rgba(0,0,0,0.22)';
            ctx.lineWidth = 1;
            ctx.strokeRect(x0 + 0.5, y0 + 0.5, s - 1, s - 1);
          }
        }
      }

      // 3. Platforms, Doors, Furniture, Torches
      if (chkFurn.checked) {
        for (const [x, y, tId, , slope, , , fy] of currentBP.cells) {
          if (tId === null) continue;
          const info = getTileInfo(tId);
          if (info.cat === 'solid') continue;
          const x0 = x * s, y0 = y * s;
          if (info.cat === 'platform') {
            const barH = Math.max(3, Math.floor(s / 3));
            if (slope === 2) {
              ctx.fillStyle = rgbStr(info.color);
              ctx.beginPath();
              ctx.moveTo(x0, y0 + s);
              ctx.lineTo(x0 + s - barH, y0);
              ctx.lineTo(x0 + s, y0);
              ctx.lineTo(x0 + s, y0 + barH);
              ctx.lineTo(x0 + barH, y0 + s);
              ctx.closePath();
              ctx.fill();
              ctx.strokeStyle = 'rgba(242,206,152,0.85)';
              ctx.beginPath(); ctx.moveTo(x0, y0 + s); ctx.lineTo(x0 + s, y0); ctx.stroke();
            } else if (slope === 1) {
              ctx.fillStyle = rgbStr(info.color);
              ctx.beginPath();
              ctx.moveTo(x0, y0);
              ctx.lineTo(x0 + barH, y0);
              ctx.lineTo(x0 + s, y0 + s);
              ctx.lineTo(x0 + s - barH, y0 + s);
              ctx.lineTo(x0, y0 + barH);
              ctx.closePath();
              ctx.fill();
              ctx.strokeStyle = 'rgba(242,206,152,0.85)';
              ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + s, y0 + s); ctx.stroke();
            } else {
              ctx.fillStyle = rgbStr(info.color);
              ctx.fillRect(x0, y0, s, barH);
              ctx.strokeStyle = 'rgba(38,24,12,0.65)';
              ctx.beginPath();
              ctx.moveTo(x0, y0 + barH);
              ctx.lineTo(x0 + s, y0 + barH);
              ctx.stroke();
            }
          } else if (info.cat === 'door') {
            const pad = Math.max(2, Math.floor(s * 0.2));
            ctx.fillStyle = rgbStr(info.color);
            ctx.fillRect(x0 + pad, y0, s - pad * 2, s);
            ctx.strokeStyle = 'rgba(42,24,12,0.9)';
            ctx.strokeRect(x0 + pad + 0.5, y0 + 0.5, s - pad * 2 - 1, s - 1);
            if (fy === 18) {
              ctx.fillStyle = '#f5d046';
              ctx.beginPath();
              ctx.arc(x0 + s - pad - 3, y0 + s / 2, Math.max(1.5, s * 0.1), 0, Math.PI * 2);
              ctx.fill();
            }
          } else if (info.cat === 'torch') {
            const cx = x0 + s / 2, cy = y0 + s / 2;
            const g = ctx.createRadialGradient(cx, cy - 2, 1, cx, cy - 2, s * 1.1);
            g.addColorStop(0, 'rgba(255,212,64,0.45)');
            g.addColorStop(1, 'rgba(255,196,56,0)');
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(cx, cy - 2, s * 1.1, 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = '#744c26';
            ctx.fillRect(cx - 1.5, cy, 3, s / 2 - 1);
            ctx.fillStyle = '#ffd440';
            ctx.beginPath();
            ctx.arc(cx, cy - 2, Math.max(2.5, s * 0.18), 0, Math.PI * 2);
            ctx.fill();
            ctx.fillStyle = '#fff9c4';
            ctx.beginPath();
            ctx.arc(cx, cy - 2.5, Math.max(1.2, s * 0.09), 0, Math.PI * 2);
            ctx.fill();
          } else {
            ctx.fillStyle = rgbStr(info.color, 0.92);
            ctx.fillRect(x0 + 1, y0 + 1, s - 2, s - 2);
            ctx.strokeStyle = 'rgba(20,14,8,0.65)';
            ctx.strokeRect(x0 + 1.5, y0 + 1.5, s - 3, s - 3);
          }
        }
      }

      // 4. Grid
      if (chkGrid.checked && s >= 10) {
        ctx.strokeStyle = isLight ? 'rgba(30,41,59,0.12)' : 'rgba(148,163,184,0.16)';
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let gx = 0; gx <= w; gx++) {
          ctx.moveTo(gx * s + 0.5, 0);
          ctx.lineTo(gx * s + 0.5, h * s);
        }
        for (let gy = 0; gy <= h; gy++) {
          ctx.moveTo(0, gy * s + 0.5);
          ctx.lineTo(w * s, gy * s + 0.5);
        }
        ctx.stroke();
      }

      // 5. Player 2x3 silhouettes
      if (chkPlayer.checked && currentBP.markers) {
        for (const [px, yFeet] of currentBP.markers) {
          const x0 = px * s + 1;
          const y0 = (yFeet - 2) * s + 1;
          ctx.fillStyle = 'rgba(56,189,248,0.34)';
          ctx.fillRect(x0, y0, 2 * s - 2, 3 * s - 2);
          ctx.strokeStyle = 'rgba(224,242,254,0.92)';
          ctx.lineWidth = 2;
          ctx.strokeRect(x0, y0, 2 * s - 2, 3 * s - 2);
          ctx.fillStyle = 'rgba(224,242,254,0.8)';
          ctx.beginPath();
          ctx.arc(x0 + s - 1, y0 + s * 0.45, Math.max(3, s * 0.28), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Hover highlight
      if (hoveredCell) {
        const [hx, hy] = hoveredCell;
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = 2;
        ctx.strokeRect(hx * s + 1, hy * s + 1, s - 2, s - 2);
      }
    }

    canvas.addEventListener('mousemove', (e) => {
      const rect = canvas.getBoundingClientRect();
      const s = parseInt(zoomRange.value, 10);
      const x = Math.floor((e.clientX - rect.left) / s);
      const y = Math.floor((e.clientY - rect.top) / s);
      if (x < 0 || y < 0 || x >= currentBP.width || y >= currentBP.height) {
        hoveredCell = null;
        hoverInfo.textContent = 'Passe o mouse sobre a grade';
        draw();
        return;
      }
      hoveredCell = [x, y];
      const cell = cellMap.get(`${x},${y}`);
      if (!cell) {
        hoverInfo.textContent = `(${x}, ${y}) vazio`;
      } else {
        const [, , tId, wId, slope, half, fx, fy] = cell;
        const parts = [`(${x}, ${y})`];
        if (tId !== null) parts.push(getTileInfo(tId).name + (slope ? ` [slope ${slope}]` : half ? ' [half]' : ''));
        if (wId !== null) parts.push(`Parede: ${getWallInfo(wId).name}`);
        if (tId !== null && fx >= 0 && fy >= 0) parts.push(`f(${fx},${fy})`);
        hoverInfo.textContent = parts.join(' • ');
      }
      draw();
    });

    canvas.addEventListener('mouseleave', () => {
      hoveredCell = null;
      hoverInfo.textContent = 'Passe o mouse sobre a grade';
      draw();
    });

    // Client-side ZIP + TWST v1 parser for local .twpack drag-and-drop / file picker
    async function inflateRaw(bytes) {
      const ds = new DecompressionStream('deflate-raw');
      const writer = ds.writable.getWriter();
      writer.write(bytes);
      writer.close();
      const buf = await new Response(ds.readable).arrayBuffer();
      return new Uint8Array(buf);
    }

    async function readZipEntries(arrayBuffer) {
      const view = new DataView(arrayBuffer);
      const u8 = new Uint8Array(arrayBuffer);
      const dec = new TextDecoder('utf-8');
      const entries = {};
      let off = 0;
      while (off + 30 <= u8.length) {
        const sig = view.getUint32(off, true);
        if (sig !== 0x04034b50) break;
        const method = view.getUint16(off + 8, true);
        const compSize = view.getUint32(off + 18, true);
        const nameLen = view.getUint16(off + 26, true);
        const extraLen = view.getUint16(off + 28, true);
        const name = dec.decode(u8.subarray(off + 30, off + 30 + nameLen));
        const dataStart = off + 30 + nameLen + extraLen;
        const raw = u8.subarray(dataStart, dataStart + compSize);
        if (method === 0) entries[name] = raw;
        else if (method === 8) entries[name] = await inflateRaw(raw);
        off = dataStart + compSize;
      }
      return entries;
    }

    async function loadTwpackFile(file) {
      try {
        statusMsg.textContent = `Carregando ${file.name}...`;
        const buf = await file.arrayBuffer();
        const entries = await readZipEntries(buf);
        const dec = new TextDecoder('utf-8');
        const manifest = JSON.parse(dec.decode(entries['manifest.json']));
        const structure = JSON.parse(dec.decode(entries[manifest.files.structure]));
        const tilesBytes = entries[manifest.files.tiles];
        const tv = new DataView(tilesBytes.buffer, tilesBytes.byteOffset, tilesBytes.byteLength);
        const cellCount = tv.getUint32(8, true);
        const recSize = tv.getUint16(6, true);
        const cells = [];
        for (let i = 0; i < cellCount; i++) {
          const o = 12 + i * recSize;
          const x = tv.getUint32(o, true);
          const y = tv.getUint32(o + 4, true);
          const tileId = tv.getUint16(o + 8, true);
          const wallId = tv.getUint16(o + 10, true);
          const fx = tv.getInt16(o + 12, true);
          const fy = tv.getInt16(o + 14, true);
          const twstSlope = tv.getUint8(o + 21);
          const active = tv.getUint8(o + 22);
          if (!active && wallId === 0) continue;
          const slope = twstSlope === 2 ? 1 : twstSlope === 3 ? 2 : 0;
          const half = twstSlope === 1 ? 1 : 0;
          cells.push([x, y, active ? tileId : null, wallId !== 0 ? wallId : null, slope, half, fx, fy]);
        }
        const key = 'local_' + file.name;
        BLUEPRINTS[key] = {
          name: structure.name || file.name,
          source: file.name,
          width: structure.width,
          height: structure.height,
          markers: [],
          cells,
        };
        populateSelect();
        loadBP(key);
        statusMsg.textContent = `Aberto: ${file.name} (${structure.width}×${structure.height})`;
      } catch (err) {
        statusMsg.textContent = `Erro ao ler .twpack: ${err.message}`;
      }
    }

    document.getElementById('fileInput').addEventListener('change', (e) => {
      if (e.target.files[0]) loadTwpackFile(e.target.files[0]);
    });

    const dropZone = document.getElementById('dropZone');
    dropZone.addEventListener('dragover', (e) => { e.preventDefault(); });
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      if (e.dataTransfer.files[0]) loadTwpackFile(e.dataTransfer.files[0]);
    });

    bpSelect.addEventListener('change', (e) => loadBP(e.target.value));
    zoomRange.addEventListener('input', draw);
    [chkWalls, chkBlocks, chkFurn, chkGrid, chkPlayer].forEach(el => el.addEventListener('change', draw));
    window.addEventListener('themechange', draw);

    populateSelect();
    loadBP(currentKey);
  </script>
</body>
</html>
"""


def build_viewer_html(output_path: str | Path, files: Iterable[tuple[str, Path, list[list[int]]]]) -> Path:
    tiles, walls = _build_catalog_js()
    blueprints = {}
    for key, path, markers in files:
        if path.exists():
            blueprints[key] = _serialize_twpack(path, markers)

    html = (
        HTML_TEMPLATE
        .replace("__TILE_CATALOG__", json.dumps(tiles, separators=(",", ":")))
        .replace("__WALL_CATALOG__", json.dumps(walls, separators=(",", ":")))
        .replace("__BLUEPRINTS__", json.dumps(blueprints, separators=(",", ":")))
    )
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    targets = [
        (
            "vila_arvore_v4",
            ROOT / "output" / "vila_arvore_v4.twpack",
            [[21, 29], [52, 29], [80, 37], [108, 29]],
        ),
        (
            "vila_arvore_calamity",
            ROOT / "output" / "vila_arvore_calamity.twpack",
            [[39, 39], [56, 39], [76, 39], [19, 31]],
        ),
        (
            "base_principal_calamity",
            ROOT / "output" / "base_principal_calamity.twpack",
            [[40, 35], [16, 25], [40, 17], [22, 43]],
        ),
        ("casa_pre_hardmode", ROOT / "output" / "casa_pre_hardmode.twpack", [[4, 20], [15, 20], [16, 13]]),
        ("tiny_wooden_house", ROOT / "samples" / "calibracao.twpack", [[3, 13]]),
    ]
    out_file = build_viewer_html(ROOT / "output" / "visualizador.html", targets)
    print(f"Visualizador salvo em: {out_file}")
