import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algo_visualizer.graph_model import Graph


def make_triangle():
    g = Graph()
    a = g.add_node(0, 0)
    b = g.add_node(10, 0)
    c = g.add_node(5, 8)
    g.add_edge(a.id, b.id)
    g.add_edge(b.id, c.id)
    g.add_edge(a.id, c.id)
    return g, a, b, c


def test_labels_are_assigned_in_order():
    g = Graph()
    assert g.add_node(0, 0).label == "A"
    assert g.add_node(1, 1).label == "B"


def test_duplicate_and_self_edges_are_rejected():
    g, a, b, _ = make_triangle()
    assert g.add_edge(a.id, b.id) is False   # already exists
    assert g.add_edge(a.id, a.id) is False   # self loop
    assert len(g.edges) == 3


def test_removing_a_node_removes_its_edges():
    g, a, _, _ = make_triangle()
    g.remove_node(a.id)
    assert len(g.edges) == 1
    assert a.id not in g.nodes


def test_neighbours_follow_edge_insertion_order():
    g, a, b, c = make_triangle()
    assert g.neighbours(a.id) == [b.id, c.id]


def test_save_and_load_round_trip():
    g, *_ = make_triangle()
    clone = Graph.from_dict(g.to_dict())
    assert len(clone.nodes) == 3
    assert len(clone.edges) == 3
    assert {n.label for n in clone.nodes.values()} == {"A", "B", "C"}
