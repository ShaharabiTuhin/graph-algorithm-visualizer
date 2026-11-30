"""
app.py - the Tkinter window (v2).

Why v2 looks different under the hood from a typical Tkinter tutorial:

* Layout is a GRID with fixed column widths, not pack(). With pack(),
  one widget asking for too much room (a default 80-column Text widget
  asks for ~580px) can squeeze a whole side panel out of the window on
  some platforms - that is exactly what happened on macOS in v1.
* Controls are ttk widgets on the "clam" theme. The native macOS
  (Aqua) theme ignores background/foreground colours, which made v1
  render white-on-white on a Mac. Clam is drawn by Tk itself, so the
  chalkboard colours apply identically on Windows, macOS and Linux.
* The board background is also drawn as a canvas rectangle, so the
  board is dark even if a platform theme paints the canvas white.
* The window has one fixed size. A teaching tool does not need to be
  responsive; it needs to look right every single time it opens.

Layout (grid):
        col 0 (176px)     col 1 (724px)        col 2 (300px)
 row 0  tools/examples    canvas + play bar    queue / order / log
 row 1  status bar (spans all three columns)
"""

import json
import math
import random
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import theme as T
from .graph_model import Graph
from .presets import PRESETS
from .traversal import bfs_steps, dfs_steps

MODES = ("Add node", "Add edge", "Move", "Set start", "Delete")


class VisualizerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Graph Visualizer - BFS & DFS, step by step")
        self.resizable(False, False)
        self.configure(bg=T.PANEL_BG)

        self.graph = Graph()
        self.mode = tk.StringVar(value="Add node")
        self.algorithm = tk.StringVar(value="BFS")
        self.speed_ms = tk.IntVar(value=900)
        self.start_id = None

        self._edge_from = None
        self._drag_id = None
        self._steps = []
        self._step_index = -1
        self._playing = False
        self._after_id = None

        self._setup_style()
        self._build_layout()
        self._load_preset("Binary tree")
        self._set_status("Draw your own graph, or pick an example. "
                         "Choose a start node, then press Play.")

    # ------------------------------------------------------------------
    # style - clam theme, coloured by hand
    # ------------------------------------------------------------------
    def _setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=T.PANEL_BG, foreground=T.TEXT,
                        font=T.FONT_NORMAL)
        style.configure("TFrame", background=T.PANEL_BG)
        style.configure("TLabel", background=T.PANEL_BG, foreground=T.TEXT)
        style.configure("Dim.TLabel", foreground=T.TEXT_DIM,
                        font=T.FONT_SMALL)
        style.configure("Title.TLabel", font=T.FONT_TITLE)
        style.configure("Accent.TLabel", foreground=T.ACCENT,
                        font=("Helvetica", 11, "bold"))
        style.configure("TButton", background=T.PANEL_EDGE,
                        foreground=T.TEXT, font=T.FONT_SMALL,
                        padding=(8, 4), borderwidth=0)
        style.map("TButton",
                  background=[("active", T.ACCENT)],
                  foreground=[("active", "#10181a")])
        style.configure("Play.TButton", font=T.FONT_NORMAL,
                        padding=(5, 3))
        style.configure("TRadiobutton", background=T.PANEL_BG,
                        foreground=T.TEXT, font=T.FONT_NORMAL)
        style.map("TRadiobutton",
                  foreground=[("active", T.ACCENT)],
                  indicatorcolor=[("selected", T.ACCENT),
                                    ("!selected", T.PANEL_EDGE)])
        style.configure("TScale", background=T.PANEL_BG,
                        troughcolor=T.PANEL_EDGE)

    # ------------------------------------------------------------------
    # layout - grid, fixed sizes, nothing can be squeezed out
    # ------------------------------------------------------------------
    def _build_layout(self):
        self.columnconfigure(0, minsize=176)
        self.columnconfigure(1, minsize=724)
        self.columnconfigure(2, minsize=300)
        self.rowconfigure(0, minsize=560)

        left = ttk.Frame(self, width=176)
        left.grid(row=0, column=0, sticky="ns", padx=(10, 4), pady=10)
        left.grid_propagate(False)
        left.columnconfigure(0, minsize=156)

        ttk.Label(left, text="Graph Visualizer",
                  style="Title.TLabel").grid(sticky="w")
        ttk.Label(left, text="Draw it. Watch it\nbeing traversed.",
                  style="Dim.TLabel").grid(sticky="w", pady=(2, 6))

        self._section(left, "Tool")
        for name in MODES:
            ttk.Radiobutton(left, text=name, value=name,
                            variable=self.mode,
                            command=self._cancel_partial_edge
                            ).grid(sticky="w", pady=1)

        self._section(left, "Examples")
        for name in PRESETS:
            ttk.Button(left, text=name,
                       command=lambda n=name: self._load_preset(n)
                       ).grid(sticky="ew", pady=2)

        self._section(left, "Graph")
        ttk.Button(left, text="Random graph",
                   command=self._random_graph).grid(sticky="ew", pady=2)
        ttk.Button(left, text="Save as JSON",
                   command=self._save_graph).grid(sticky="ew", pady=2)
        ttk.Button(left, text="Open JSON",
                   command=self._open_graph).grid(sticky="ew", pady=2)
        ttk.Button(left, text="Clear everything",
                   command=self._clear_graph).grid(sticky="ew", pady=2)

        centre = ttk.Frame(self, width=724)
        centre.grid(row=0, column=1, sticky="ns", padx=4, pady=10)
        centre.grid_propagate(False)

        self.canvas = tk.Canvas(centre, width=T.CANVAS_W,
                                height=T.CANVAS_H, bg=T.BOARD_BG,
                                highlightthickness=1,
                                highlightbackground=T.PANEL_EDGE)
        self.canvas.grid(sticky="nw")
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)

        bar = ttk.Frame(centre)
        bar.grid(sticky="w", pady=(8, 0))
        ttk.Label(bar, text="Algorithm", style="Dim.TLabel"
                  ).grid(row=0, column=0, padx=(0, 4))
        ttk.Radiobutton(bar, text="BFS", value="BFS",
                        variable=self.algorithm,
                        command=self._reset_traversal
                        ).grid(row=0, column=1)
        ttk.Radiobutton(bar, text="DFS", value="DFS",
                        variable=self.algorithm,
                        command=self._reset_traversal
                        ).grid(row=0, column=2)
        ttk.Button(bar, text="Step back", style="Play.TButton",
                   command=self._step_back).grid(row=0, column=3, padx=(6, 0))
        ttk.Button(bar, text="Play / Pause", style="Play.TButton",
                   command=self._toggle_play).grid(row=0, column=4, padx=2)
        ttk.Button(bar, text="Step", style="Play.TButton",
                   command=self._step_forward).grid(row=0, column=5)
        ttk.Button(bar, text="Reset", style="Play.TButton",
                   command=self._reset_traversal).grid(row=0, column=6, padx=2)
        ttk.Label(bar, text="Speed", style="Dim.TLabel"
                  ).grid(row=0, column=7, padx=(4, 1))
        ttk.Scale(bar, from_=200, to=2000, variable=self.speed_ms,
                  length=64).grid(row=0, column=8)

        right = ttk.Frame(self, width=300)
        right.grid(row=0, column=2, sticky="ns", padx=(4, 10), pady=10)
        right.grid_propagate(False)

        self.frontier_title = ttk.Label(right, text="Queue (frontier)",
                                        style="Accent.TLabel")
        self.frontier_title.grid(sticky="w")
        self.frontier_label = tk.Label(right, text="(press Play or Step)",
                                       bg=T.PANEL_BG, fg=T.TEXT,
                                       font=T.FONT_MONO, justify="left",
                                       wraplength=280)
        self.frontier_label.grid(sticky="w", pady=(2, 10))

        self._section(right, "Visit order")
        self.visited_label = tk.Label(right, text="-", bg=T.PANEL_BG,
                                      fg=T.TEXT, font=T.FONT_MONO,
                                      justify="left", wraplength=280)
        self.visited_label.grid(sticky="w", pady=(2, 10))

        self._section(right, "What is happening")
        self.log = tk.Text(right, width=34, height=16, bg=T.BOARD_BG,
                           fg=T.TEXT, font=T.FONT_SMALL, wrap="word",
                           relief="flat", padx=8, pady=8, state="disabled")
        self.log.grid(sticky="w")

        tk.Label(right, bg=T.PANEL_BG, fg=T.TEXT_DIM, font=T.FONT_SMALL,
                 justify="left",
                 text="Legend\n"
                      "  orange  = visiting now\n"
                      "  yellow  = in queue / on stack\n"
                      "  green   = finished\n"
                      "  ring    = start node"
                 ).grid(sticky="w", pady=(10, 0))

        self.status = tk.Label(self, text="", bg=T.PANEL_EDGE, fg=T.TEXT,
                               font=T.FONT_SMALL, anchor="w", padx=10, pady=4)
        self.status.grid(row=1, column=0, columnspan=3, sticky="ew")

    def _section(self, parent, title):
        ttk.Label(parent, text=title.upper(), style="Dim.TLabel"
                  ).grid(sticky="w", pady=(12, 4))

    # ------------------------------------------------------------------
    # drawing - rebuilt from scratch on every change; one place decides
    # how a graph looks, so the picture can never drift from the model
    # ------------------------------------------------------------------
    def _current_step(self):
        if 0 <= self._step_index < len(self._steps):
            return self._steps[self._step_index]
        return None

    def redraw(self):
        self.canvas.delete("all")
        # board background as a drawn item, not only a widget colour -
        # some platform themes paint widgets white no matter what
        self.canvas.create_rectangle(0, 0, T.CANVAS_W, T.CANVAS_H,
                                     fill=T.BOARD_BG, outline="")
        step = self._current_step()

        for a, b in self.graph.edges:
            na, nb = self.graph.nodes[a], self.graph.nodes[b]
            active = step and step.active_edge and {a, b} == set(step.active_edge)
            self.canvas.create_line(
                na.x, na.y, nb.x, nb.y,
                fill=T.EDGE_ACTIVE if active else T.EDGE,
                width=3 if active else 2)

        if self._edge_from is not None and self._edge_from in self.graph.nodes:
            n = self.graph.nodes[self._edge_from]
            self.canvas.create_oval(n.x - T.NODE_RADIUS - 5,
                                    n.y - T.NODE_RADIUS - 5,
                                    n.x + T.NODE_RADIUS + 5,
                                    n.y + T.NODE_RADIUS + 5,
                                    outline=T.ACCENT, width=2)

        for node in self.graph.nodes.values():
            fill, outline = T.NODE_DEFAULT, T.NODE_OUTLINE
            if step:
                if node.id == step.current:
                    fill, outline = T.NODE_CURRENT, T.TEXT
                elif node.id in step.visited:
                    fill, outline = T.NODE_VISITED, T.TEXT
                elif node.id in step.frontier or node.id in step.discovered:
                    fill, outline = T.NODE_FRONTIER, "#10181a"
            r = T.NODE_RADIUS
            self.canvas.create_oval(node.x - r, node.y - r,
                                    node.x + r, node.y + r,
                                    fill=fill, outline=outline, width=2)
            if node.id == self.start_id:
                self.canvas.create_oval(node.x - r - 4, node.y - r - 4,
                                        node.x + r + 4, node.y + r + 4,
                                        outline=T.NODE_START, width=2)
            self.canvas.create_text(
                node.x, node.y, text=node.label,
                fill="#10181a" if fill in (T.NODE_FRONTIER, T.NODE_VISITED,
                                           T.NODE_CURRENT) else T.TEXT,
                font=T.FONT_NODE)

        self._refresh_side_panel(step)

    def _refresh_side_panel(self, step):
        kind = "Queue" if self.algorithm.get() == "BFS" else "Stack"
        self.frontier_title.config(text=f"{kind} (frontier)")
        if not step:
            self.frontier_label.config(text="(press Play or Step)")
            self.visited_label.config(text="-")
            return
        labels = [self.graph.nodes[i].label for i in step.frontier
                  if i in self.graph.nodes]
        self.frontier_label.config(
            text=" -> ".join(labels) if labels else "(empty)")
        order = [self.graph.nodes[i].label for i in step.visited
                 if i in self.graph.nodes]
        self.visited_label.config(text=" -> ".join(order) if order else "-")

    # ------------------------------------------------------------------
    # mouse handling
    # ------------------------------------------------------------------
    def _node_at(self, x, y):
        for node in reversed(list(self.graph.nodes.values())):
            if math.hypot(node.x - x, node.y - y) <= T.NODE_RADIUS + 4:
                return node
        return None

    def _edge_at(self, x, y, tolerance=7):
        def dist_to_segment(px, py, ax, ay, bx, by):
            dx, dy = bx - ax, by - ay
            if dx == dy == 0:
                return math.hypot(px - ax, py - ay)
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy)
                              / (dx * dx + dy * dy)))
            return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

        for a, b in self.graph.edges:
            na, nb = self.graph.nodes[a], self.graph.nodes[b]
            if dist_to_segment(x, y, na.x, na.y, nb.x, nb.y) <= tolerance:
                return (a, b)
        return None

    def _on_click(self, event):
        mode = self.mode.get()
        node = self._node_at(event.x, event.y)

        if mode == "Add node":
            if node is None:
                new = self.graph.add_node(event.x, event.y)
                if self.start_id is None:
                    self.start_id = new.id
                self._after_graph_edit(f"Added node {new.label}.")
        elif mode == "Add edge":
            if node is None:
                return
            if self._edge_from is None:
                self._edge_from = node.id
                self._set_status(f"Edge starts at {node.label} - "
                                 "now click the second node.")
                self.redraw()
            else:
                if self.graph.add_edge(self._edge_from, node.id):
                    self._set_status(
                        f"Edge {self.graph.nodes[self._edge_from].label}"
                        f" - {node.label} added.")
                else:
                    self._set_status("That edge already exists "
                                     "(or it points to itself).")
                self._edge_from = None
                self._after_graph_edit()
        elif mode == "Move":
            if node:
                self._drag_id = node.id
        elif mode == "Set start":
            if node:
                self.start_id = node.id
                self._reset_traversal()
                self._set_status(f"Start node is now {node.label}.")
        elif mode == "Delete":
            if node:
                label = node.label
                if node.id == self.start_id:
                    self.start_id = None
                self.graph.remove_node(node.id)
                self._after_graph_edit(f"Deleted node {label} "
                                       "and its edges.")
            else:
                edge = self._edge_at(event.x, event.y)
                if edge:
                    self.graph.remove_edge(*edge)
                    self._after_graph_edit("Edge deleted.")

    def _on_drag(self, event):
        if self.mode.get() == "Move" and self._drag_id is not None:
            self.graph.move_node(self._drag_id, event.x, event.y)
            self.redraw()

    def _on_release(self, _event):
        self._drag_id = None

    def _cancel_partial_edge(self):
        self._edge_from = None
        self.redraw()

    # ------------------------------------------------------------------
    # traversal playback
    # ------------------------------------------------------------------
    def _prepare_steps(self):
        if self.graph.is_empty():
            messagebox.showinfo("Nothing to traverse",
                                "Add at least one node first.")
            return False
        if self.start_id is None or self.start_id not in self.graph.nodes:
            self.start_id = next(iter(self.graph.nodes))
        fn = bfs_steps if self.algorithm.get() == "BFS" else dfs_steps
        self._steps = list(fn(self.graph, self.start_id))
        self._step_index = -1
        self._clear_log()
        return bool(self._steps)

    def _step_forward(self):
        if not self._steps and not self._prepare_steps():
            return
        if self._step_index >= len(self._steps) - 1:
            self._stop_playing()
            return
        self._step_index += 1
        self._show_step()

    def _step_back(self):
        self._stop_playing()
        if self._step_index > 0:
            self._step_index -= 1
            self._show_step(log_it=False)

    def _show_step(self, log_it=True):
        step = self._current_step()
        self.redraw()
        if step and log_it:
            self._log(f"{self._step_index + 1}. {step.message}")
            self._set_status(step.message)

    def _toggle_play(self):
        if self._playing:
            self._stop_playing()
            return
        if self._step_index >= len(self._steps) - 1:
            if not self._prepare_steps():
                return
        self._playing = True
        self._play_tick()

    def _play_tick(self):
        if not self._playing:
            return
        if self._step_index >= len(self._steps) - 1:
            self._stop_playing()
            return
        self._step_index += 1
        self._show_step()
        if self._step_index >= len(self._steps) - 1:
            self._stop_playing()
            return
        self._after_id = self.after(self.speed_ms.get(), self._play_tick)

    def _stop_playing(self):
        self._playing = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None

    def _reset_traversal(self):
        self._stop_playing()
        self._steps = []
        self._step_index = -1
        self._clear_log()
        self.redraw()

    # ------------------------------------------------------------------
    # graph actions
    # ------------------------------------------------------------------
    def _after_graph_edit(self, message=None):
        self._reset_traversal()
        if message:
            self._set_status(message)

    def _load_preset(self, name):
        self.graph = PRESETS[name]()
        self.start_id = next(iter(self.graph.nodes), None)
        self._edge_from = None
        self._after_graph_edit(f"Example loaded: {name}. "
                               "Start node is A - press Play.")

    def _random_graph(self):
        self.graph = Graph()
        count = random.randint(6, 9)
        placed = []
        for _ in range(count):
            x, y = 60, 50
            for _try in range(60):
                x = random.randint(50, 650)
                y = random.randint(40, 460)
                if all(math.hypot(x - px, y - py) > 95 for px, py in placed):
                    break
            placed.append((x, y))
            self.graph.add_node(x, y)
        ids = list(self.graph.nodes)
        for a, b in zip(ids, ids[1:]):
            self.graph.add_edge(a, b)
        for _ in range(count):
            self.graph.add_edge(random.choice(ids), random.choice(ids))
        self.start_id = ids[0]
        self._after_graph_edit("Random connected graph generated.")

    def _clear_graph(self):
        if self.graph.is_empty():
            return
        if messagebox.askyesno("Clear graph",
                               "Delete every node and edge?"):
            self.graph.clear()
            self.start_id = None
            self._edge_from = None
            self._after_graph_edit("Board cleared.")

    def _save_graph(self):
        if self.graph.is_empty():
            messagebox.showinfo("Nothing to save", "The board is empty.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON files", "*.json")],
            title="Save graph")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(self.graph.to_dict(), fh, indent=2)
            self._set_status(f"Saved to {path}")
        except OSError as exc:
            messagebox.showerror("Could not save", str(exc))

    def _open_graph(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json")], title="Open graph")
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as fh:
                self.graph = Graph.from_dict(json.load(fh))
        except (OSError, ValueError, KeyError) as exc:
            messagebox.showerror("Could not open that file", str(exc))
            return
        self.start_id = next(iter(self.graph.nodes), None)
        self._after_graph_edit(f"Loaded {path}")

    # ------------------------------------------------------------------
    # small helpers
    # ------------------------------------------------------------------
    def _set_status(self, text):
        self.status.config(text=text)

    def _log(self, text):
        self.log.config(state="normal")
        self.log.insert("end", text + "\n\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _clear_log(self):
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")


def main():
    app = VisualizerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
