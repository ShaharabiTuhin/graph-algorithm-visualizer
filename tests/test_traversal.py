import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from algo_visualizer.graph_model import Graph
from algo_visualizer.presets import binary_tree, two_components
from algo_visualizer.traversal import bfs_steps, dfs_steps


def labels_of(graph, ids):
    return [graph.nodes[i].label for i in ids]


def final_visited(graph, steps):
    return labels_of(graph, steps[-1].visited or steps[-2].visited)


def test_bfs_visits_level_by_level_on_a_tree():
    g = binary_tree()
    start = next(n.id for n in g.nodes.values() if n.label == "A")
    steps = list(bfs_steps(g, start))
    order = labels_of(g, steps[-2].visited)
    # BFS on this tree is exactly level order
    assert order == ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K"]


def test_dfs_goes_deep_before_it_goes_wide():
    g = binary_tree()
    start = next(n.id for n in g.nodes.values() if n.label == "A")
    steps = list(dfs_steps(g, start))
    order = labels_of(g, steps[-2].visited)
    assert order[:4] == ["A", "B", "D", "H"]
    assert set(order) == set("ABCDEFGHIJK")


def test_both_algorithms_report_unreachable_nodes():
    g = two_components()
    start = next(n.id for n in g.nodes.values() if n.label == "A")
    for fn in (bfs_steps, dfs_steps):
        steps = list(fn(g, start))
        assert "Never reached" in steps[-1].message
        visited = labels_of(g, steps[-1].visited)
        assert set(visited) == {"A", "B", "C"}


def test_empty_start_is_safe():
    g = Graph()
    assert list(bfs_steps(g, 999)) == []
    assert list(dfs_steps(g, 999)) == []


def test_every_step_has_an_explanation():
    g = binary_tree()
    start = next(iter(g.nodes))
    for fn in (bfs_steps, dfs_steps):
        for step in fn(g, start):
            assert step.message.strip()
