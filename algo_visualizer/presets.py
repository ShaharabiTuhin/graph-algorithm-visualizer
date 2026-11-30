"""
presets.py - example graphs, laid out for a roughly 760x560 canvas.
Positions are hand-placed so the examples look tidy on first load;
if the window is bigger the graph simply sits in the top-left area,
which is fine for a teaching tool.
"""

from .graph_model import Graph


def _build(points, edges):
    g = Graph()
    ids = {}
    for label, (x, y) in points.items():
        ids[label] = g.add_node(x, y, label=label).id
    for a, b in edges:
        g.add_edge(ids[a], ids[b])
    return g


def binary_tree():
    points = {
        "A": (380, 60),
        "B": (200, 160), "C": (560, 160),
        "D": (110, 270), "E": (290, 270), "F": (470, 270), "G": (650, 270),
        "H": (65, 380), "I": (155, 380), "J": (245, 380), "K": (335, 380),
    }
    edges = [("A", "B"), ("A", "C"), ("B", "D"), ("B", "E"),
             ("C", "F"), ("C", "G"), ("D", "H"), ("D", "I"),
             ("E", "J"), ("E", "K")]
    return _build(points, edges)


def cycle_with_chord():
    points = {
        "A": (380, 70), "B": (580, 170), "C": (540, 370),
        "D": (220, 370), "E": (180, 170),
    }
    edges = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "E"),
             ("E", "A"), ("A", "C")]
    return _build(points, edges)


def grid_3x3():
    points, edges = {}, []
    labels = [["A", "B", "C"], ["D", "E", "F"], ["G", "H", "I"]]
    for r in range(3):
        for c in range(3):
            points[labels[r][c]] = (220 + c * 170, 90 + r * 160)
    for r in range(3):
        for c in range(3):
            if c < 2:
                edges.append((labels[r][c], labels[r][c + 1]))
            if r < 2:
                edges.append((labels[r][c], labels[r + 1][c]))
    return _build(points, edges)


def two_components():
    points = {
        "A": (150, 120), "B": (300, 120), "C": (225, 240),
        "D": (520, 140), "E": (650, 240), "F": (520, 340),
    }
    edges = [("A", "B"), ("B", "C"), ("A", "C"),
             ("D", "E"), ("E", "F")]
    return _build(points, edges)


PRESETS = {
    "Binary tree": binary_tree,
    "Cycle with a chord": cycle_with_chord,
    "Grid 3 x 3": grid_3x3,
    "Two components": two_components,
}
