/*
 * app.js - everything that touches the page: canvas drawing, mouse
 * tools and traversal playback. The graph and the algorithms live in
 * graph.js; this file only renders their state.
 *
 * Playback walks through precomputed step snapshots, so Step back is
 * just "render step n-1" and the picture can never drift out of sync
 * with the algorithm.
 */
"use strict";

const COLOURS = {
  board: "#12262b", edge: "#5e7f86", edgeActive: "#ffd166",
  node: "#1d3a40", outline: "#7fd1c0", frontier: "#ffd166",
  current: "#ef8354", visited: "#43aa8b", start: "#f9c74f",
  text: "#e8f1f2", ink: "#10181a",
};
const R = 20;

let graph = new Graph();
let mode = "add-node";
let startId = null;
let edgeFrom = null;
let dragId = null;
let steps = [];
let stepIndex = -1;
let playing = false;
let timer = null;

const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const els = {
  frontierTitle: document.getElementById("frontier-title"),
  frontier: document.getElementById("frontier"),
  visited: document.getElementById("visited"),
  log: document.getElementById("log"),
  status: document.getElementById("status"),
  speed: document.getElementById("speed"),
  file: document.getElementById("file-input"),
};

function algorithm() {
  return document.querySelector('input[name="algo"]:checked').value;
}
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
function setStatus(text, isError) {
  els.status.textContent = text;
  if (isError && !reducedMotion) { els.status.classList.remove("shake"); void els.status.offsetWidth; els.status.classList.add("shake"); }
}
function currentStep() {
  return stepIndex >= 0 && stepIndex < steps.length ? steps[stepIndex] : null;
}

/* ---------------- drawing ---------------- */

function draw() {
  ctx.fillStyle = COLOURS.board;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const step = currentStep();

  for (const e of graph.edges) {
    const a = graph.nodes.get(e.a), b = graph.nodes.get(e.b);
    const active = step && step.current !== null &&
      ((e.a === step.current && step.discovered.includes(e.b)) ||
       (e.b === step.current && step.discovered.includes(e.a)));
    ctx.strokeStyle = active ? COLOURS.edgeActive : COLOURS.edge;
    ctx.lineWidth = active ? 3 : 2;
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }

  if (edgeFrom !== null && graph.nodes.has(edgeFrom)) {
    const n = graph.nodes.get(edgeFrom);
    ctx.strokeStyle = COLOURS.start; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(n.x, n.y, R + 5, 0, Math.PI * 2); ctx.stroke();
  }

  for (const node of graph.nodes.values()) {
    let fill = COLOURS.node, text = COLOURS.text;
    if (step) {
      if (node.id === step.current) { fill = COLOURS.current; text = COLOURS.ink; }
      else if (step.visited.includes(node.id)) { fill = COLOURS.visited; text = COLOURS.ink; }
      else if (step.frontier.includes(node.id) || step.discovered.includes(node.id)) {
        fill = COLOURS.frontier; text = COLOURS.ink;
      }
    }
    ctx.fillStyle = fill;
    ctx.strokeStyle = COLOURS.outline; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(node.x, node.y, R, 0, Math.PI * 2);
    ctx.fill(); ctx.stroke();

    if (node.id === startId) {
      ctx.strokeStyle = COLOURS.start;
      ctx.beginPath(); ctx.arc(node.x, node.y, R + 4, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = text;
    ctx.font = "bold 13px Helvetica, Arial, sans-serif";
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(node.label, node.x, node.y);
  }
  refreshPanel(step);
}

function refreshPanel(step) {
  const kind = algorithm() === "BFS" ? "Queue" : "Stack";
  els.frontierTitle.textContent = kind + " (frontier)";
  if (!step) {
    els.frontier.textContent = "(press Play or Step)";
    els.visited.textContent = "-";
    return;
  }
  const names = (ids) => ids.filter((i) => graph.nodes.has(i))
    .map((i) => graph.nodes.get(i).label).join(" -> ");
  els.frontier.textContent = step.frontier.length ? names(step.frontier) : "(empty)";
  els.visited.textContent = step.visited.length ? names(step.visited) + `  (${step.visited.length}/${graph.nodes.size})` : "-";
}

/* ---------------- mouse tools ---------------- */

function pos(evt) {
  const rect = canvas.getBoundingClientRect();
  return { x: (evt.clientX - rect.left) * (canvas.width / rect.width),
           y: (evt.clientY - rect.top) * (canvas.height / rect.height) };
}
function nodeAt(x, y) {
  const nodes = [...graph.nodes.values()].reverse();
  for (const n of nodes) {
    if (Math.hypot(n.x - x, n.y - y) <= R + 4) return n;
  }
  return null;
}
function edgeAt(x, y) {
  for (const e of graph.edges) {
    const a = graph.nodes.get(e.a), b = graph.nodes.get(e.b);
    const dx = b.x - a.x, dy = b.y - a.y;
    const len2 = dx * dx + dy * dy;
    let t = len2 ? ((x - a.x) * dx + (y - a.y) * dy) / len2 : 0;
    t = Math.max(0, Math.min(1, t));
    if (Math.hypot(x - (a.x + t * dx), y - (a.y + t * dy)) <= 7) return e;
  }
  return null;
}

canvas.addEventListener("pointerdown", (evt) => {
  const { x, y } = pos(evt);
  const node = nodeAt(x, y);

  if (mode === "add-node") {
    if (!node) {
      const created = graph.addNode(x, y);
      if (startId === null) startId = created.id;
      afterEdit(`Added node ${created.label}.`);
    }
  } else if (mode === "add-edge") {
    if (!node) return;
    if (edgeFrom === null) {
      edgeFrom = node.id;
      setStatus(`Edge starts at ${node.label} - now click the second node.`);
      draw();
    } else {
      setStatus(graph.addEdge(edgeFrom, node.id)
        ? `Edge ${graph.nodes.get(edgeFrom).label} - ${node.label} added.`
        : "That edge already exists (or it points to itself).");
      edgeFrom = null;
      afterEdit();
    }
  } else if (mode === "move") {
    if (node) { dragId = node.id; canvas.setPointerCapture(evt.pointerId); }
  } else if (mode === "set-start") {
    if (node) {
      startId = node.id;
      resetTraversal();
      setStatus(`Start node is now ${node.label}.`);
    }
  } else if (mode === "delete") {
    if (node) {
      if (node.id === startId) startId = null;
      graph.removeNode(node.id);
      afterEdit(`Deleted node ${node.label} and its edges.`);
    } else {
      const e = edgeAt(x, y);
      if (e) { graph.removeEdge(e.a, e.b); afterEdit("Edge deleted."); }
    }
  }
});

canvas.addEventListener("pointermove", (evt) => {
  if (mode === "move" && dragId !== null) {
    const { x, y } = pos(evt);
    const n = graph.nodes.get(dragId);
    if (n) { n.x = x; n.y = y; draw(); }
  }
});
canvas.addEventListener("pointerup", () => { dragId = null; });

/* ---------------- playback ---------------- */

function prepare() {
  if (graph.isEmpty()) { setStatus("Add at least one node first."); return false; }
  if (startId === null || !graph.nodes.has(startId)) {
    startId = graph.nodes.keys().next().value;
  }
  steps = (algorithm() === "BFS" ? bfsSteps : dfsSteps)(graph, startId);
  stepIndex = -1;
  els.log.innerHTML = "";
  return steps.length > 0;
}
function showStep(logIt) {
  const step = currentStep();
  draw();
  if (step && logIt) {
    const p = document.createElement("p");
    p.textContent = `${stepIndex + 1}. ${step.message}`;
    els.log.appendChild(p);
    els.log.scrollTop = els.log.scrollHeight;
    setStatus(step.message);
  }
}
function stepForward() {
  if (!steps.length && !prepare()) return;
  if (stepIndex >= steps.length - 1) { stopPlay(); return; }
  stepIndex += 1; showStep(true);
}
function stepBack() {
  stopPlay();
  if (stepIndex > 0) { stepIndex -= 1; showStep(false); }
}
function stopPlay() {
  playing = false;
  document.getElementById("btn-play").textContent = "Play / Pause";
  if (timer) { clearTimeout(timer); timer = null; }
}
function togglePlay() {
  if (playing) { stopPlay(); return; }
  if (stepIndex >= steps.length - 1 && !prepare()) return;
  playing = true;
  document.getElementById("btn-play").textContent = "Pause";
  (function tick() {
    if (!playing) return;
    if (stepIndex >= steps.length - 1) { stopPlay(); return; }
    stepIndex += 1; showStep(true);
    if (stepIndex >= steps.length - 1) { stopPlay(); return; }
    timer = setTimeout(tick, +els.speed.value);
  })();
}
function resetTraversal() {
  stopPlay(); steps = []; stepIndex = -1;
  els.log.innerHTML = "";
  draw();
}
function afterEdit(message) {
  resetTraversal();
  if (message) setStatus(message);
}

/* ---------------- buttons and presets ---------------- */

document.getElementById("tools").addEventListener("click", (evt) => {
  const btn = evt.target.closest("[data-mode]");
  if (!btn) return;
  mode = btn.dataset.mode;
  edgeFrom = null;
  document.querySelectorAll("#tools .tool")
    .forEach((b) => b.classList.toggle("active", b === btn));
  draw();
});

const presetBox = document.getElementById("presets");
for (const name of Object.keys(PRESETS)) {
  const b = document.createElement("button");
  b.textContent = name;
  b.addEventListener("click", () => loadPreset(name));
  presetBox.appendChild(b);
}
function loadPreset(name) {
  graph = PRESETS[name]();
  startId = graph.nodes.keys().next().value ?? null;
  edgeFrom = null;
  afterEdit(`Example loaded: ${name}. Start node is A - press Play.`);
}

document.getElementById("btn-random").addEventListener("click", () => {
  graph = new Graph();
  const placed = [];
  const count = 6 + Math.floor(Math.random() * 4);
  for (let i = 0; i < count; i++) {
    let x = 50, y = 40;
    for (let tries = 0; tries < 60; tries++) {
      x = 50 + Math.random() * 600; y = 40 + Math.random() * 420;
      if (placed.every(([px, py]) => Math.hypot(x - px, y - py) > 95)) break;
    }
    placed.push([x, y]);
    graph.addNode(x, y);
  }
  const ids = [...graph.nodes.keys()];
  ids.forEach((id, i) => { if (i) graph.addEdge(ids[i - 1], id); });
  for (let i = 0; i < count; i++) {
    graph.addEdge(ids[Math.floor(Math.random() * ids.length)],
                  ids[Math.floor(Math.random() * ids.length)]);
  }
  startId = ids[0];
  afterEdit("Random connected graph generated.");
});

document.getElementById("btn-clear").addEventListener("click", () => {
  if (graph.isEmpty()) return;
  if (confirm("Delete every node and edge?")) {
    graph.clear(); startId = null; edgeFrom = null;
    afterEdit("Board cleared.");
  }
});

document.getElementById("btn-save").addEventListener("click", () => {
  if (graph.isEmpty()) { setStatus("Nothing to save - the board is empty."); return; }
  const blob = new Blob([JSON.stringify(graph.toJSON(), null, 2)],
                        { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "graph.json";
  a.click();
  URL.revokeObjectURL(a.href);
  setStatus("\u2713 Graph downloaded as graph.json.");
});

document.getElementById("btn-open").addEventListener("click", () => els.file.click());
els.file.addEventListener("change", () => {
  const file = els.file.files[0];
  if (!file) return;
  if (file.size > 1024*1024) { setStatus("That file is larger than 1 MB - not a saved graph.", true); els.file.value=""; return; }
  file.text().then((text) => {
    try {
      graph = Graph.fromJSON(JSON.parse(text));
      startId = graph.nodes.keys().next().value ?? null;
      afterEdit(`Loaded ${file.name}.`);
    } catch (err) {
      setStatus("Could not open that file - it is not a saved graph JSON.", true);
    }
  });
});

document.getElementById("btn-play").addEventListener("click", togglePlay);
document.getElementById("btn-step").addEventListener("click", stepForward);
document.getElementById("btn-back").addEventListener("click", stepBack);
document.getElementById("btn-reset").addEventListener("click", resetTraversal);
document.querySelectorAll('input[name="algo"]').forEach((r) =>
  r.addEventListener("change", resetTraversal));
document.addEventListener("keydown", (evt) => {
  if (evt.code === "Space" && evt.target === document.body) {
    evt.preventDefault(); togglePlay();
  }
});

/* speed slider value is the delay between steps in ms:
   200 = fast, 2000 = slow. */

/* ---------------- go ---------------- */
loadPreset("Binary tree");
setStatus("Draw your own graph, or pick an example. " +
          "Choose a start node, then press Play.");
