"""
graph_model.py - the graph itself, nothing about drawing lives here.

I kept the model completely separate from Tkinter on purpose. The canvas
code changes whenever I feel like tweaking the UI, but BFS does not care
what colour a node is - it only needs nodes, edges and neighbours.
Keeping them apart also means the model can be unit-tested headlessly.
"""

from dataclasses import dataclass, field


@dataclass
class Node:
    id: int
    label: str
    x: float
    y: float


@dataclass
class Graph:
    """A small undirected graph with positioned nodes."""

    nodes: dict = field(default_factory=dict)      # id -> Node
    edges: list = field(default_factory=list)      # list of (id_a, id_b)
    _next_id: int = 1

    # -- labels ---------------------------------------------------------
    def _next_label(self):
        # A, B, ... Z, AA, AB ... spreadsheet style, graphs rarely get
        # past Z in a teaching tool but there is no reason to crash at 27.
        used = {n.label for n in self.nodes.values()}
        n = 1
        while True:
            label = ""
            m = n
            while m > 0:
                m, r = divmod(m - 1, 26)
                label = chr(65 + r) + label
            if label not in used:
                return label
            n += 1

    # -- nodes ----------------------------------------------------------
    def add_node(self, x, y, label=None):
        node = Node(id=self._next_id, label=label or self._next_label(),
                    x=float(x), y=float(y))
        self.nodes[node.id] = node
        self._next_id += 1
        return node

    def remove_node(self, node_id):
        if node_id not in self.nodes:
            return
        del self.nodes[node_id]
        self.edges = [(a, b) for (a, b) in self.edges
                      if a != node_id and b != node_id]

    def move_node(self, node_id, x, y):
        node = self.nodes.get(node_id)
        if node:
            node.x, node.y = float(x), float(y)

    # -- edges ----------------------------------------------------------
    def add_edge(self, a, b):
        """Returns True if the edge was added, False if it is a no-op."""
        if a == b or a not in self.nodes or b not in self.nodes:
            return False
        if self.has_edge(a, b):
            return False
        self.edges.append((a, b))
        return True

    def has_edge(self, a, b):
        return (a, b) in self.edges or (b, a) in self.edges

    def remove_edge(self, a, b):
        self.edges = [(x, y) for (x, y) in self.edges
                      if not ({x, y} == {a, b})]

    def neighbours(self, node_id):
        """Neighbour ids in the order the edges were drawn.

        Insertion order (not alphabetical) is deliberate: the traversal
        then matches what the student sees on the canvas, left to right
        in the order they built the graph.
        """
        result = []
        for a, b in self.edges:
            if a == node_id and b not in result:
                result.append(b)
            elif b == node_id and a not in result:
                result.append(a)
        return result

    # -- whole graph ----------------------------------------------------
    def clear(self):
        self.nodes.clear()
        self.edges.clear()
        self._next_id = 1

    def is_empty(self):
        return not self.nodes

    # -- serialisation --------------------------------------------------
    def to_dict(self):
        return {
            "nodes": [{"id": n.id, "label": n.label, "x": n.x, "y": n.y}
                      for n in self.nodes.values()],
            "edges": [{"a": a, "b": b} for a, b in self.edges],
        }

    @classmethod
    def from_dict(cls, data):
        graph = cls()
        for item in data.get("nodes", []):
            node = Node(id=int(item["id"]), label=str(item["label"]),
                        x=float(item["x"]), y=float(item["y"]))
            graph.nodes[node.id] = node
        graph._next_id = (max(graph.nodes) + 1) if graph.nodes else 1
        for item in data.get("edges", []):
            graph.add_edge(int(item["a"]), int(item["b"]))
        return graph
