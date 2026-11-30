/* Node tests for web/graph.js - run: node tests/test_web_traversal.js */
"use strict";
const assert = require("assert");
const { Graph, bfsSteps, dfsSteps, PRESETS } =
  require("../web/graph.js");

const labels = (g, ids) => ids.map((i) => g.nodes.get(i).label);
const startOf = (g, label) =>
  [...g.nodes.values()].find((n) => n.label === label).id;

// BFS on the binary tree is exactly level order
{
  const g = PRESETS["Binary tree"]();
  const steps = bfsSteps(g, startOf(g, "A"));
  assert.deepStrictEqual(labels(g, steps[steps.length - 2].visited),
    ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]);
}

// DFS dives deep first
{
  const g = PRESETS["Binary tree"]();
  const steps = dfsSteps(g, startOf(g, "A"));
  assert.deepStrictEqual(labels(g, steps[steps.length - 2].visited).slice(0, 4),
    ["A", "B", "D", "H"]);
}

// unreachable nodes are reported by both algorithms
{
  const g = PRESETS["Two components"]();
  for (const fn of [bfsSteps, dfsSteps]) {
    const steps = fn(g, startOf(g, "A"));
    assert.ok(steps[steps.length - 1].message.includes("Never reached"));
    assert.deepStrictEqual(
      new Set(labels(g, steps[steps.length - 1].visited)),
      new Set(["A", "B", "C"]));
  }
}

// graph housekeeping: duplicates, self loops, round-trip JSON
{
  const g = new Graph();
  const a = g.addNode(0, 0), b = g.addNode(10, 0);
  assert.strictEqual(g.addEdge(a.id, b.id), true);
  assert.strictEqual(g.addEdge(a.id, b.id), false);
  assert.strictEqual(g.addEdge(a.id, a.id), false);
  const clone = Graph.fromJSON(JSON.parse(JSON.stringify(g.toJSON())));
  assert.strictEqual(clone.nodes.size, 2);
  assert.strictEqual(clone.edges.length, 1);
  assert.deepStrictEqual(bfsSteps(g, 999), []);
}

console.log("web traversal tests: all passed");
