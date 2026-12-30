# Graph Algorithm Visualizer

Draw a graph with your mouse, then watch **BFS** and **DFS** walk through it
step by step — with the queue/stack, the visit order and a plain-English
explanation of every single step on screen at the same time.

Built to close the gap between reading pseudocode in a textbook and actually
*seeing* what the frontier does. No graph has to be typed in as an adjacency
list: you draw it, you pick a start node, you press Play.

![The visualizer running, mid-BFS on the binary tree example](docs/screenshot.png)

![Theme](https://img.shields.io/badge/theme-chalkboard%20dark-12262b)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies](https://img.shields.io/badge/runtime%20dependencies-none-success)
![Tests](https://img.shields.io/badge/tests-10%20passing-success)

---

## Features

- **Draw your own graph** — add nodes, connect them with edges, drag them
  around, delete nodes/edges, set any node as the start node
- **Step-by-step BFS and DFS** — Play/Pause, Step forward, Step back, and a
  speed slider (200 ms – 2000 ms per step)
- **Live frontier panel** — the queue (BFS) or stack (DFS) is shown as it
  grows and shrinks, next to the visit order so far
- **A written explanation for every step** — *"Visit B. New neighbours D, E
  join the back of the queue."* — plus a clear message when part of the graph
  is unreachable (disconnected component)
- **Colour-coded states** — orange = visiting now, yellow = in the frontier,
  green = finished, ring = start node
- **Ready-made examples** — binary tree, cycle with a chord, 3×3 grid, and a
  two-component graph for demonstrating unreachable nodes
- **Random graph generator** (always connected, so a traversal never
  silently misses nodes)
- **Save / load graphs as JSON** — prepare a graph once, reuse it in class
- **Zero runtime dependencies** — Python standard library only

## Quick start — web version (recommended)

Open `web/index.html` in any browser. That is the whole install:
no server, no build step, no dependencies. It works offline, and it
looks identical on macOS, Windows and Linux because the browser, not
the operating system, draws every pixel.

The web version is vanilla HTML/CSS/JavaScript with a `<canvas>`
board — the same step-snapshot engine as the desktop version, ported
to `web/graph.js`, which is also unit-tested under Node
(`node tests/test_web_traversal.js`).

## Desktop version (Python / Tkinter)

The original desktop app is in `algo_visualizer/`, started with:

```bash
python main.py        # on macOS: python3 main.py
```

You need Python 3.10+ with Tkinter (bundled with the python.org and
macOS installers; on Debian/Ubuntu: `sudo apt install python3-tk`).
Note: some macOS Python/Tk builds render Tk windows incorrectly
(blank or white-on-white). That platform issue is exactly why the
web version above is now the primary one — the desktop code is kept
because the model/view separation and the generator design are the
parts worth discussing in an interview.

That is all — there is nothing to `pip install` to run the app.

## How to use it

| Tool | What it does |
|---|---|
| Add node | Click empty board space to drop a node (labelled A, B, C…) |
| Add edge | Click the first node, then the second node |
| Move | Drag a node to a new position |
| Set start | Click the node the traversal should start from |
| Delete | Click a node (its edges go too) or click an edge |

Then choose **BFS** or **DFS** and use **Play / Pause**, **Step** and
**Step back**. Changing the graph or the algorithm resets the traversal,
because the old steps no longer describe the graph on the board.

## Running the tests

The graph model and both traversals are covered by unit tests that run
without a display:

```bash
pip install pytest
python -m pytest tests/ -q
# 10 passed
```

## Project structure

```
graph-algo-visualizer/
├── web/                     # primary version - open index.html
│   ├── index.html
│   ├── style.css            # hand-written chalkboard theme, no framework
│   ├── graph.js             # graph + BFS/DFS step engine (DOM-free, tested)
│   └── app.js               # canvas drawing, mouse tools, playback
├── main.py                  # desktop entry point: python main.py
├── algo_visualizer/
│   ├── graph_model.py       # nodes, edges, neighbours, JSON (de)serialising
│   ├── traversal.py         # BFS / DFS as step generators (snapshot per step)
│   ├── presets.py           # hand-laid-out example graphs
│   ├── theme.py             # the chalkboard colour palette and fonts
│   └── app.py               # the Tkinter window, canvas and playback
├── tests/
│   ├── test_graph_model.py
│   ├── test_traversal.py
│   └── test_web_traversal.js   # node tests/test_web_traversal.js
└── examples/
    └── sample_graph.json    # a saved binary-tree graph you can open
```

## Design decisions worth talking about in an interview

1. **Algorithms yield snapshots, not callbacks.** Each traversal is a
   generator that yields a complete `Step` (current node, frontier,
   discovered, visited, message). The UI never reaches inside the
   algorithm — it just renders step *n*. That is what makes Step back,
   Pause and the speed slider trivial, and it makes the algorithms
   testable in isolation.
2. **Model and view are separate.** `graph_model.py` knows nothing about
   Tkinter or colours. All 10 tests run headlessly in CI.
3. **Neighbours follow edge insertion order**, not alphabetical order, so
   the traversal matches the order in which the student drew the graph.
4. **DFS is iterative with an explicit stack**, so the stack shown on
   screen is the real data structure doing the work — not a simulation of
   the call stack.
5. **The canvas redraws from scratch on every change.** With teaching-size
   graphs (dozens of nodes) that is simpler and safer than tracking
   individual canvas item ids, and there is exactly one place that decides
   how a graph looks.

## Roadmap / known limits

- Weighted graphs + Dijkstra are the natural next step (the `Step`
  snapshot design already supports a priority-queue frontier)
- Directed edges (currently the graph is undirected)
- Exporting a traversal as an animated GIF for slides

## What this project demonstrates

Python · Tkinter desktop GUI · data structures & graph algorithms ·
generator-based design · separation of model and view · unit testing
with pytest · JSON serialisation · event-driven programming

---

*Part of a six-project portfolio series, each project in a different
stack and a different visual identity.*

## Changelog

### 2026-12-30 — Reel bundle update

Pop-in log entries, error shake on bad JSON, success checks, visited count (n/total), Play/Pause button state, tool press feedback, canvas aspect-ratio (no layout shift), reduced-motion support, 1MB JSON upload guard. Skipped: search/debounce/skeleton/lazy-load (no search, no images, instant local app), Redis/load balancer/circuit breaker/scaling/Brotli/CAPTCHA, confetti/glitch/magnetic (frequent-use tool).
