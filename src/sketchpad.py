"""Generate a standalone interactive scribble/annotation tool for blueprint previews.

Works 100% offline in any Linux/Windows/macOS browser and in Antigravity:
- Freehand pencil, arrow, rectangle highlight, eraser, undo, clear
- Numbered text notes pinned to exact blueprint tile coordinates (x, y)
- Zoom slider + color picker + brush size
- Export merged annotated PNG to send straight back in chat
- Copy all notes as Markdown/text with tile coordinates
- Load any other local PNG image as background
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Rabiscar Blueprint — Terraria</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
</head>
<body class="bg-[var(--background)] text-[var(--foreground)] antialiased m-0 p-4">
  <div class="max-w-7xl mx-auto space-y-3">
    <!-- Header -->
    <header class="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-[var(--border)]">
      <div>
        <h1 class="text-lg font-semibold leading-tight">Quadro de Rabisco — <span id="bpLabel">Vila Árvore Calamity</span></h1>
        <p class="text-xs text-[var(--muted-foreground)] mt-0.5">Desenhe, faça setas, marque áreas e adicione notas com coordenadas reais do blueprint. Depois clique em <strong>Baixar PNG anotado</strong> e mande aqui no chat.</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <label class="text-xs px-2.5 py-1.5 rounded-md bg-[var(--card)] border border-[var(--border)] cursor-pointer hover:opacity-90">
          Trocar imagem
          <input id="imgUpload" type="file" accept="image/png,image/jpeg,image/webp" class="hidden" />
        </label>
        <button id="btnCopyNotes" class="text-xs px-2.5 py-1.5 rounded-md bg-[var(--secondary)] text-[var(--secondary-foreground)] font-medium cursor-pointer hover:opacity-90">
          Copiar notas
        </button>
        <button id="btnExport" class="text-xs px-3 py-1.5 rounded-md bg-[var(--primary)] text-[var(--primary-foreground)] font-medium cursor-pointer hover:opacity-90">
          Baixar PNG anotado
        </button>
      </div>
    </header>

    <!-- Toolbar -->
    <div class="flex flex-wrap items-center justify-between gap-3 p-2.5 rounded-lg bg-[var(--card)] border border-[var(--border)] text-xs">
      <div class="flex flex-wrap items-center gap-1.5" id="toolGroup">
        <button data-tool="pen" class="tool-btn px-2.5 py-1 rounded border border-[var(--border)] font-medium cursor-pointer">Lápis</button>
        <button data-tool="arrow" class="tool-btn px-2.5 py-1 rounded border border-[var(--border)] font-medium cursor-pointer">Seta</button>
        <button data-tool="rect" class="tool-btn px-2.5 py-1 rounded border border-[var(--border)] font-medium cursor-pointer">Caixa</button>
        <button data-tool="note" class="tool-btn px-2.5 py-1 rounded border border-[var(--border)] font-medium cursor-pointer">Nota #</button>
        <button data-tool="eraser" class="tool-btn px-2.5 py-1 rounded border border-[var(--border)] font-medium cursor-pointer">Borracha</button>
        <span class="w-px h-5 bg-[var(--border)] mx-1"></span>
        <button id="btnUndo" class="px-2.5 py-1 rounded border border-[var(--border)] hover:opacity-80 cursor-pointer">Desfazer</button>
        <button id="btnClear" class="px-2.5 py-1 rounded border border-[var(--border)] text-[var(--error)] hover:opacity-80 cursor-pointer">Limpar</button>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <div class="flex items-center gap-1" id="colorGroup">
          <button data-color="#ef4444" class="color-btn w-5 h-5 rounded-full border-2 cursor-pointer" style="background:#ef4444" title="Vermelho"></button>
          <button data-color="#facc15" class="color-btn w-5 h-5 rounded-full border-2 cursor-pointer" style="background:#facc15" title="Amarelo"></button>
          <button data-color="#38bdf8" class="color-btn w-5 h-5 rounded-full border-2 cursor-pointer" style="background:#38bdf8" title="Ciano"></button>
          <button data-color="#22c55e" class="color-btn w-5 h-5 rounded-full border-2 cursor-pointer" style="background:#22c55e" title="Verde"></button>
          <button data-color="#ffffff" class="color-btn w-5 h-5 rounded-full border-2 cursor-pointer" style="background:#ffffff" title="Branco"></button>
        </div>
        <label class="flex items-center gap-1.5 text-[var(--muted-foreground)]">
          Traço
          <input id="sizeRange" type="range" min="2" max="12" value="4" class="w-16 accent-[var(--primary)]" />
        </label>
        <label class="flex items-center gap-1.5 text-[var(--muted-foreground)]">
          Zoom
          <input id="zoomRange" type="range" min="50" max="250" step="10" value="100" class="w-20 accent-[var(--primary)]" />
          <span id="zoomLabel" class="font-mono tabular-nums w-9 text-right">100%</span>
        </label>
      </div>
    </div>

    <!-- Main workspace -->
    <div class="grid grid-cols-1 lg:grid-cols-4 gap-3 items-start">
      <div class="lg:col-span-3 rounded-lg bg-[var(--card)] border border-[var(--border)] overflow-hidden">
        <div class="flex flex-wrap items-center justify-between gap-2 px-3 py-1.5 border-b border-[var(--border)] text-xs text-[var(--muted-foreground)]">
          <span id="coordReadout" class="font-mono tabular-nums">Bloco: (-, -)</span>
          <span id="statusReadout">Ferramenta: Lápis</span>
        </div>
        <div class="overflow-auto p-3 flex justify-start">
          <div id="stageWrap" class="relative shrink-0" style="transform-origin: top left;">
            <canvas id="bgCanvas" class="block rounded border border-[var(--border)]"></canvas>
            <canvas id="drawCanvas" class="absolute inset-0 block cursor-crosshair"></canvas>
            <canvas id="previewCanvas" class="absolute inset-0 block pointer-events-none"></canvas>
          </div>
        </div>
      </div>

      <!-- Notes Sidebar -->
      <aside class="rounded-lg bg-[var(--card)] border border-[var(--border)] overflow-hidden">
        <div class="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
          <h2 class="text-xs font-semibold uppercase tracking-wide text-[var(--muted-foreground)]">Notas no Mapa</h2>
          <span id="noteCount" class="text-xs font-mono tabular-nums text-[var(--muted-foreground)]">0</span>
        </div>
        <div id="noteComposer" class="hidden p-2.5 border-b border-[var(--border)] bg-[var(--background)] space-y-2 text-xs">
          <div class="flex items-center justify-between">
            <span class="font-medium">Nova nota em <code id="noteCoordLabel" class="font-mono">(-, -)</code></span>
            <button id="btnCancelNote" class="text-[var(--muted-foreground)] cursor-pointer hover:opacity-80">Cancelar</button>
          </div>
          <input id="noteInput" type="text" placeholder="Ex.: virar escada pra fora..." class="w-full px-2 py-1.5 rounded border border-[var(--border)] bg-[var(--card)] text-[var(--foreground)] focus:outline-none focus:ring-1 focus:ring-[var(--primary)]" />
          <button id="btnSaveNote" class="w-full py-1.5 rounded bg-[var(--primary)] text-[var(--primary-foreground)] font-medium cursor-pointer hover:opacity-90">Salvar nota</button>
        </div>
        <div id="notesList" class="p-2.5 space-y-2 text-xs max-h-[520px] overflow-y-auto">
          <p class="text-[var(--muted-foreground)]">Selecione <strong>Nota #</strong> e clique no mapa para deixar uma instrução exata com coordenada <code>(x, y)</code>.</p>
        </div>
      </aside>
    </div>
  </div>

  <script>
    const INITIAL_META = __META_JSON__;
    const INITIAL_PNG_DATA_URL = __PNG_DATA_URL__;

    const bgCanvas = document.getElementById('bgCanvas');
    const drawCanvas = document.getElementById('drawCanvas');
    const previewCanvas = document.getElementById('previewCanvas');
    const bgCtx = bgCanvas.getContext('2d');
    const drawCtx = drawCanvas.getContext('2d');
    const previewCtx = previewCanvas.getContext('2d');
    const stageWrap = document.getElementById('stageWrap');
    const coordReadout = document.getElementById('coordReadout');
    const statusReadout = document.getElementById('statusReadout');
    const zoomRange = document.getElementById('zoomRange');
    const zoomLabel = document.getElementById('zoomLabel');
    const sizeRange = document.getElementById('sizeRange');
    const notesList = document.getElementById('notesList');
    const noteCount = document.getElementById('noteCount');

    let tool = 'pen';
    let color = '#ef4444';
    let isDrawing = false;
    let startPt = null;
    let undoStack = [];
    let notes = [];
    let baseImg = new Image();
    let tileCellSize = INITIAL_META.cell_size || 11;
    let gridW = INITIAL_META.width || 128;
    let gridH = INITIAL_META.height || 64;

    function updateToolUI() {
      document.querySelectorAll('.tool-btn').forEach(btn => {
        const active = btn.dataset.tool === tool;
        btn.style.background = active ? 'var(--primary)' : 'transparent';
        btn.style.color = active ? 'var(--primary-foreground)' : 'var(--foreground)';
      });
      const labels = {
        pen: 'Lápis (arraste para rabiscar)',
        arrow: 'Seta (arraste do início à ponta)',
        rect: 'Caixa (arraste para destacar área)',
        note: 'Nota # (clique para marcar ponto)',
        eraser: 'Borracha (apaga rabiscos)',
      };
      statusReadout.textContent = labels[tool] || tool;
    }

    function updateColorUI() {
      document.querySelectorAll('.color-btn').forEach(btn => {
        btn.style.borderColor = btn.dataset.color === color ? 'var(--foreground)' : 'transparent';
        btn.style.transform = btn.dataset.color === color ? 'scale(1.18)' : 'scale(1)';
      });
    }

    function applyZoom() {
      const z = parseInt(zoomRange.value, 10) / 100;
      zoomLabel.textContent = `${zoomRange.value}%`;
      const w = bgCanvas.width * z;
      const h = bgCanvas.height * z;
      bgCanvas.style.width = `${w}px`;
      bgCanvas.style.height = `${h}px`;
      drawCanvas.style.width = `${w}px`;
      drawCanvas.style.height = `${h}px`;
      previewCanvas.style.width = `${w}px`;
      previewCanvas.style.height = `${h}px`;
      stageWrap.style.width = `${w}px`;
      stageWrap.style.height = `${h}px`;
    }

    function loadBackgroundImage(src) {
      baseImg = new Image();
      baseImg.onload = () => {
        bgCanvas.width = baseImg.width;
        bgCanvas.height = baseImg.height;
        drawCanvas.width = baseImg.width;
        drawCanvas.height = baseImg.height;
        previewCanvas.width = baseImg.width;
        previewCanvas.height = baseImg.height;
        bgCtx.drawImage(baseImg, 0, 0);
        undoStack = [];
        notes = [];
        renderNotesList();
        applyZoom();
      };
      baseImg.src = src;
    }

    function pushUndo() {
      undoStack.push(drawCtx.getImageData(0, 0, drawCanvas.width, drawCanvas.height));
      if (undoStack.length > 25) undoStack.shift();
    }

    function getCanvasPt(e) {
      const rect = drawCanvas.getBoundingClientRect();
      const sx = drawCanvas.width / rect.width;
      const sy = drawCanvas.height / rect.height;
      return {
        x: (e.clientX - rect.left) * sx,
        y: (e.clientY - rect.top) * sy,
      };
    }

    function toTile(pt) {
      return {
        tx: Math.floor(pt.x / tileCellSize),
        ty: Math.floor(pt.y / tileCellSize),
      };
    }

    function drawArrow(ctx, x1, y1, x2, y2, strokeColor, lw) {
      const headLen = Math.max(10, lw * 3.2);
      const angle = Math.atan2(y2 - y1, x2 - x1);
      ctx.save();
      ctx.strokeStyle = strokeColor;
      ctx.fillStyle = strokeColor;
      ctx.lineWidth = lw;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x2, y2);
      ctx.lineTo(x2 - headLen * Math.cos(angle - Math.PI / 6), y2 - headLen * Math.sin(angle - Math.PI / 6));
      ctx.lineTo(x2 - headLen * Math.cos(angle + Math.PI / 6), y2 - headLen * Math.sin(angle + Math.PI / 6));
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    function drawNotePin(ctx, note) {
      ctx.save();
      ctx.fillStyle = note.color;
      ctx.strokeStyle = '#0f172a';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(note.x, note.y, 11, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = '#0f172a';
      ctx.font = 'bold 12px monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(String(note.id), note.x, note.y + 0.5);
      ctx.restore();
    }

    function renderNotesList() {
      noteCount.textContent = String(notes.length);
      if (notes.length === 0) {
        notesList.innerHTML = `<p class="text-[var(--muted-foreground)]">Selecione <strong>Nota #</strong> e clique no mapa para deixar uma instrução exata com coordenada <code>(x, y)</code>.</p>`;
        return;
      }
      notesList.innerHTML = notes.map(n => `
        <div class="p-2 rounded border border-[var(--border)] bg-[var(--background)] space-y-1">
          <div class="flex items-center justify-between gap-2">
            <span class="font-semibold flex items-center gap-1.5">
              <span class="w-4 h-4 rounded-full inline-flex items-center justify-center text-[10px] font-mono text-black" style="background:${n.color}">${n.id}</span>
              <span class="font-mono text-[var(--muted-foreground)]">(${n.tx}, ${n.ty})</span>
            </span>
            <button data-del="${n.id}" class="text-[var(--error)] cursor-pointer hover:opacity-80">×</button>
          </div>
          <p class="break-words">${n.text}</p>
        </div>
      `).join('');
      notesList.querySelectorAll('[data-del]').forEach(btn => {
        btn.addEventListener('click', () => {
          const id = parseInt(btn.dataset.del, 10);
          notes = notes.filter(n => n.id !== id);
          redrawOverlayPins();
          renderNotesList();
        });
      });
    }

    const noteComposer = document.getElementById('noteComposer');
    const noteCoordLabel = document.getElementById('noteCoordLabel');
    const noteInput = document.getElementById('noteInput');
    const btnSaveNote = document.getElementById('btnSaveNote');
    const btnCancelNote = document.getElementById('btnCancelNote');
    let pendingNote = null;

    function openNoteComposer(pt) {
      const { tx, ty } = toTile(pt);
      pendingNote = { x: pt.x, y: pt.y, tx, ty, color };
      noteCoordLabel.textContent = `(${tx}, ${ty})`;
      noteComposer.classList.remove('hidden');
      noteInput.value = '';
      redrawOverlayPins();
      noteInput.focus();
    }

    function closeNoteComposer() {
      pendingNote = null;
      noteComposer.classList.add('hidden');
      redrawOverlayPins();
    }

    function commitPendingNote() {
      if (!pendingNote) return;
      const text = noteInput.value.trim();
      if (!text) {
        noteInput.focus();
        return;
      }
      const id = notes.length ? notes[notes.length - 1].id + 1 : 1;
      notes.push({ id, ...pendingNote, text });
      closeNoteComposer();
      renderNotesList();
      statusReadout.textContent = `Nota #${id} salva em (${notes[notes.length - 1].tx}, ${notes[notes.length - 1].ty}).`;
    }

    btnSaveNote.addEventListener('click', commitPendingNote);
    btnCancelNote.addEventListener('click', closeNoteComposer);
    noteInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); commitPendingNote(); }
      if (e.key === 'Escape') { e.preventDefault(); closeNoteComposer(); }
    });

    function redrawOverlayPins() {
      previewCtx.clearRect(0, 0, previewCanvas.width, previewCanvas.height);
      for (const n of notes) drawNotePin(previewCtx, n);
      if (pendingNote) {
        previewCtx.save();
        previewCtx.strokeStyle = pendingNote.color;
        previewCtx.fillStyle = 'rgba(15, 23, 42, 0.55)';
        previewCtx.lineWidth = 2;
        previewCtx.beginPath();
        previewCtx.arc(pendingNote.x, pendingNote.y, 11, 0, Math.PI * 2);
        previewCtx.fill();
        previewCtx.stroke();
        previewCtx.fillStyle = pendingNote.color;
        previewCtx.font = 'bold 12px monospace';
        previewCtx.textAlign = 'center';
        previewCtx.textBaseline = 'middle';
        previewCtx.fillText('+', pendingNote.x, pendingNote.y + 0.5);
        previewCtx.restore();
      }
    }

    drawCanvas.addEventListener('pointerdown', (e) => {
      const pt = getCanvasPt(e);
      if (tool === 'note') {
        openNoteComposer(pt);
        return;
      }
      isDrawing = true;
      startPt = pt;
      pushUndo();
      drawCanvas.setPointerCapture(e.pointerId);
      if (tool === 'pen' || tool === 'eraser') {
        drawCtx.save();
        drawCtx.lineCap = 'round';
        drawCtx.lineJoin = 'round';
        drawCtx.lineWidth = parseInt(sizeRange.value, 10) * (tool === 'eraser' ? 3 : 1);
        drawCtx.globalCompositeOperation = tool === 'eraser' ? 'destination-out' : 'source-over';
        drawCtx.strokeStyle = color;
        drawCtx.beginPath();
        drawCtx.moveTo(pt.x, pt.y);
      }
    });

    drawCanvas.addEventListener('pointermove', (e) => {
      const pt = getCanvasPt(e);
      const { tx, ty } = toTile(pt);
      if (tx >= 0 && ty >= 0 && tx < gridW && ty < gridH) {
        coordReadout.textContent = `Bloco: (${tx}, ${ty})`;
      } else {
        coordReadout.textContent = 'Bloco: (-, -)';
      }
      if (!isDrawing) return;
      if (tool === 'pen' || tool === 'eraser') {
        drawCtx.lineTo(pt.x, pt.y);
        drawCtx.stroke();
      } else if (tool === 'arrow') {
        redrawOverlayPins();
        drawArrow(previewCtx, startPt.x, startPt.y, pt.x, pt.y, color, parseInt(sizeRange.value, 10));
      } else if (tool === 'rect') {
        redrawOverlayPins();
        previewCtx.save();
        previewCtx.strokeStyle = color;
        previewCtx.lineWidth = parseInt(sizeRange.value, 10);
        previewCtx.strokeRect(startPt.x, startPt.y, pt.x - startPt.x, pt.y - startPt.y);
        previewCtx.restore();
      }
    });

    drawCanvas.addEventListener('pointerup', (e) => {
      if (!isDrawing) return;
      const pt = getCanvasPt(e);
      isDrawing = false;
      if (tool === 'pen' || tool === 'eraser') {
        drawCtx.restore();
      } else if (tool === 'arrow') {
        drawArrow(drawCtx, startPt.x, startPt.y, pt.x, pt.y, color, parseInt(sizeRange.value, 10));
        redrawOverlayPins();
      } else if (tool === 'rect') {
        drawCtx.save();
        drawCtx.strokeStyle = color;
        drawCtx.lineWidth = parseInt(sizeRange.value, 10);
        drawCtx.strokeRect(startPt.x, startPt.y, pt.x - startPt.x, pt.y - startPt.y);
        drawCtx.restore();
        redrawOverlayPins();
      }
    });

    document.querySelectorAll('.tool-btn').forEach(btn => {
      btn.addEventListener('click', () => { tool = btn.dataset.tool; updateToolUI(); });
    });
    document.querySelectorAll('.color-btn').forEach(btn => {
      btn.addEventListener('click', () => { color = btn.dataset.color; updateColorUI(); });
    });
    document.getElementById('btnUndo').addEventListener('click', () => {
      if (!undoStack.length) return;
      drawCtx.putImageData(undoStack.pop(), 0, 0);
    });
    document.getElementById('btnClear').addEventListener('click', () => {
      pushUndo();
      drawCtx.clearRect(0, 0, drawCanvas.width, drawCanvas.height);
      notes = [];
      redrawOverlayPins();
      renderNotesList();
    });
    zoomRange.addEventListener('input', applyZoom);

    document.getElementById('btnCopyNotes').addEventListener('click', async () => {
      if (!notes.length) { statusReadout.textContent = 'Nenhuma nota para copiar.'; return; }
      const text = notes.map(n => `${n.id}. (${n.tx}, ${n.ty}): ${n.text}`).join('\n');
      try {
        await navigator.clipboard.writeText(text);
        statusReadout.textContent = 'Notas copiadas! Cole aqui no chat.';
      } catch {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.readOnly = true;
        ta.className = 'w-full mt-2 p-2 rounded border border-[var(--border)] bg-[var(--background)] font-mono text-xs';
        ta.rows = Math.min(8, notes.length + 1);
        notesList.prepend(ta);
        ta.select();
        statusReadout.textContent = 'Selecione e copie o texto das notas no painel lateral.';
      }
    });

    document.getElementById('btnExport').addEventListener('click', () => {
      const merged = document.createElement('canvas');
      merged.width = bgCanvas.width;
      merged.height = bgCanvas.height;
      const mctx = merged.getContext('2d');
      mctx.drawImage(bgCanvas, 0, 0);
      mctx.drawImage(drawCanvas, 0, 0);
      for (const n of notes) drawNotePin(mctx, n);
      const a = document.createElement('a');
      a.download = 'blueprint_rabiscado.png';
      a.href = merged.toDataURL('image/png');
      a.click();
      statusReadout.textContent = 'PNG anotado baixado! Envie aqui no chat.';
    });

    document.getElementById('imgUpload').addEventListener('change', (e) => {
      const f = e.target.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = () => loadBackgroundImage(reader.result);
      reader.readAsDataURL(f);
      document.getElementById('bpLabel').textContent = f.name;
    });

    updateToolUI();
    updateColorUI();
    loadBackgroundImage(INITIAL_PNG_DATA_URL);
  </script>
</body>
</html>
"""


def build_sketchpad(png_path: Path, output_path: Path, *, width: int = 128, height: int = 64, cell_size: int = 11) -> Path:
    b64 = base64.b64encode(png_path.read_bytes()).decode("ascii")
    data_url = f"data:image/png;base64,{b64}"
    meta = {"width": width, "height": height, "cell_size": cell_size}
    html = (
        HTML_TEMPLATE
        .replace("__META_JSON__", json.dumps(meta))
        .replace("__PNG_DATA_URL__", json.dumps(data_url))
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
    return output_path


if __name__ == "__main__":
    png = ROOT / "output" / "vila_arvore_v4_preview.png"
    out = ROOT / "output" / "editor_rabisco.html"
    build_sketchpad(png, out, width=136, height=58, cell_size=10)
    print(f"Editor de rabisco salvo em: {out}")
