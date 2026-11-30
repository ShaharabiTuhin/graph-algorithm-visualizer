/*
 * graph.js - the graph and the two traversals, with zero DOM code.
 *
 * This file is the web twin of the Python model in ../algo_visualizer/:
 * same insertion-order neighbours, same step-snapshot design. Because
 * it never touches the document, Node can require() it and the exact
 * code the browser runs is what the tests exercise.
 */
"use strict";

class Graph {
  constructor() {
    this.nodes = new Map();   // id -> {id, label, x, y}
    this.edges = [];          // [{a, b}]
    this._nextId = 1;
  }

  _nextLabel() {
    const used = new Set([...this.nodes.values()].map((n) => n.label));
    let n = 1;
    for (;;) {
      let m = n, label = "";
      while (m > 0) {
        const r = (m - 1) % 26;
        label = String.fromCharCode(65 + r) + label;
        m = Math.floor((m - 1) / 26);
      }
      if (!used.has(label)) return label;
      n += 1;
    }
  }

  addNode(x, y, label) {
    const node = { id: this._nextId, label: label || this._nextLabel(),
                   x: x, y: y };
    this.nodes.set(node.id, node);
    this._nextId += 1;
    return node;
  }

  removeNode(id) {
    this.nodes.delete(id);
    this.edges = this.edges.filter((e) => e.a !== id && e.b !== id);
  }

  hasEdge(a, b) {
    return this.edges.some((e) =>
      (e.a === a && e.b === b) || (e.a === b && e.b === a));
  }

  addEdge(a, b) {
    if (a === b || !this.nodes.has(a) || !this.nodes.has(b)) return false;
    if (this.hasEdge(a, b)) return false;
    this.edges.push({ a: a, b: b });
    return true;
  }

  removeEdge(a, b) {
    this.edges = this.edges.filter(
      (e) => !((e.a === a && e.b === b) || (e.a === b && e.b === a)));
  }

  neighbours(id) {
    const out = [];
    for (const e of this.edges) {
      if (e.a === id && !out.includes(e.b)) out.push(e.b);
      else if (e.b === id && !out.includes(e.a)) out.push(e.a);
    }
    return out;
  }

  clear() {
    this.nodes.clear();
    this.edges = [];
    this._nextId = 1;
  }

  isEmpty() { return this.nodes.size === 0; }

  toJSON() {
    return {
      nodes: [...this.nodes.values()],
      edges: this.edges,
    };
  }

  static fromJSON(data) {
    const g = new Graph();
    for (const n of data.nodes || []) {
      g.nodes.set(n.id, { id: n.id, label: String(n.label),
                          x: +n.x, y: +n.y });
    }
    g._nextId = g.nodes.size ? Math.max(...g.nodes.keys()) + 1 : 1;
    for (const e of data.edges || []) g.addEdge(e.a, e.b);
    return g;
  }
}

/* A Step is a full snapshot: current node, frontier, discovered,
 * visited (in order) and the sentence that explains the step. */
function bfsSteps(graph, startId) {
  const steps = [];
  if (!graph.nodes.has(startId)) return steps;
  const label = (id) => graph.nodes.get(id).label;

  const queue = [startId];
  const discovered = [startId];
  const visited = [];
  steps.push({ current: null, frontier: [...queue],
               discovered: [...discovered], visited: [],
               message: `Start at ${label(startId)}. It goes into the queue.` });

  while (queue.length) {
    const current = queue.shift();
    visited.push(current);
    const fresh = graph.neighbours(current)
      .filter((n) => !discovered.includes(n));
    for (const n of fresh) { discovered.push(n); queue.push(n); }
    steps.push({
      current: current, frontier: [...queue],
      discovered: [...discovered], visited: [...visited],
      message: fresh.length
        ? `Visit ${label(current)}. New neighbours ` +
          `${fresh.map(label).join(", ")} join the back of the queue.`
        : `Visit ${label(current)}. ` +
          `All of its neighbours were already discovered.`,
    });
  }

  const lost = [...graph.nodes.values()]
    .filter((n) => !discovered.includes(n.id)).map((n) => n.label);
  steps.push({ current: null, frontier: [], discovered: [...discovered],
               visited: [...visited],
               message: lost.length
                 ? `Done. Never reached: ${lost.join(", ")} - ` +
                   `they are in a different component.`
                 : "Done. Every node was reached." });
  return steps;
}

function dfsSteps(graph, startId) {
  const steps = [];
  if (!graph.nodes.has(startId)) return steps;
  const label = (id) => graph.nodes.get(id).label;

  const stack = [startId];
  const discovered = [startId];
  const visited = [];
  steps.push({ current: null, frontier: [...stack],
               discovered: [...discovered], visited: [],
               message: `Start at ${label(startId)}. It goes onto the stack.` });

  while (stack.length) {
    const current = stack.pop();
    if (visited.includes(current)) continue;
    visited.push(current);
    const fresh = graph.neighbours(current)
      .filter((n) => !discovered.includes(n));
    for (const n of [...fresh].reverse()) {
      discovered.push(n); stack.push(n);
    }
    steps.push({
      current: current, frontier: [...stack],
      discovered: [...discovered], visited: [...visited],
      message: fresh.length
        ? `Visit ${label(current)}. Push its new neighbours ` +
          `${fresh.map(label).join(", ")} - we dive into ` +
          `${label(fresh[0])} next.`
        : `Visit ${label(current)}. Dead end - backtrack to the stack.`,
    });
  }

  const lost = [...graph.nodes.values()]
    .filter((n) => !discovered.includes(n.id)).map((n) => n.label);
  steps.push({ current: null, frontier: [], discovered: [...discovered],
               visited: [...visited],
               message: lost.length
                 ? `Done. Never reached: ${lost.join(", ")} - ` +
                   `they are in a different component.`
                 : "Done. Every node was reached." });
  return steps;
}

/* Example graphs, hand-laid-out for a 700x500 board. */
function buildPreset(points, edges) {
  const g = new Graph();
  const ids = {};
  for (const label of Object.keys(points)) {
    ids[label] = g.addNode(points[label][0], points[label][1], label).id;
  }
  for (const [a, b] of edges) g.addEdge(ids[a], ids[b]);
  return g;
}

const PRESETS = {
  "Binary tree": () => buildPreset(
    { A: [350, 55], B: [185, 150], C: [515, 150], D: [100, 250],
      E: [270, 250], F: [430, 250], G: [600, 250], H: [60, 350],
      I: [140, 350], J: [230, 350], K: [310, 350] },
    [["A","B"],["A","C"],["B","D"],["B","E"],["C","F"],["C","G"],
     ["D","H"],["D","I"],["E","J"],["E","K"]]),

  "Cycle with a chord": () => buildPreset(
    { A: [350, 65], B: [535, 160], C: [495, 345], D: [205, 345],
      E: [165, 160] },
    [["A","B"],["B","C"],["C","D"],["D","E"],["E","A"],["A","C"]]),

  "Grid 3 x 3": () => {
    const labels = [["A","B","C"],["D","E","F"],["G","H","I"]];
    const points = {}, edges = [];
    for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
      points[labels[r][c]] = [200 + c * 150, 80 + r * 150];
      if (c < 2) edges.push([labels[r][c], labels[r][c + 1]]);
      if (r < 2) edges.push([labels[r][c], labels[r + 1][c]]);
    }
    return buildPreset(points, edges);
  },

  "Two components": () => buildPreset(
    { A: [140, 110], B: [280, 110], C: [210, 225], D: [480, 130],
      E: [600, 225], F: [480, 320] },
    [["A","B"],["B","C"],["A","C"],["D","E"],["E","F"]]),
};

if (typeof module !== "undefined" && module.exports) {
  module.exports = { Graph, bfsSteps, dfsSteps, PRESETS };
}
