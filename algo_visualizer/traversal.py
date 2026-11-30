"""
traversal.py - BFS and DFS as step generators.

Instead of running the whole algorithm and animating afterwards, each
algorithm yields a Step every time something worth looking at happens.
The UI simply walks through the steps - forwards with Play / Step,
which is also why "step back" in the UI is just re-rendering step n-1.

A Step is a snapshot, not a delta. Snapshots are a little more memory,
but graphs here have dozens of nodes, not millions, and rendering a
snapshot can never drift out of sync with the algorithm.
"""

from collections import deque
from dataclasses import dataclass, field


@dataclass
class Step:
    current: int = None                 # node being visited right now
    frontier: list = field(default_factory=list)   # queue (BFS) / stack (DFS)
    discovered: list = field(default_factory=list) # seen, not yet finished
    visited: list = field(default_factory=list)    # finished, in visit order
    active_edge: tuple = None           # (a, b) edge just traversed
    message: str = ""


def _label(graph, node_id):
    node = graph.nodes.get(node_id)
    return node.label if node else "?"


def bfs_steps(graph, start_id):
    """Breadth-first search from start_id. Yields Step snapshots."""
    if start_id not in graph.nodes:
        return

    queue = deque([start_id])
    discovered = [start_id]
    visited = []

    yield Step(frontier=list(queue), discovered=list(discovered),
               message=f"Start at {_label(graph, start_id)}. "
                       f"It goes into the queue.")

    while queue:
        current = queue.popleft()
        visited.append(current)

        new_neighbours = [n for n in graph.neighbours(current)
                          if n not in discovered]
        for n in new_neighbours:
            discovered.append(n)
            queue.append(n)

        if new_neighbours:
            names = ", ".join(_label(graph, n) for n in new_neighbours)
            msg = (f"Visit {_label(graph, current)}. "
                   f"New neighbours {names} join the back of the queue.")
        else:
            msg = (f"Visit {_label(graph, current)}. "
                   f"All of its neighbours were already discovered.")
        yield Step(current=current, frontier=list(queue),
                   discovered=list(discovered), visited=list(visited),
                   message=msg)

    unreachable = [n.label for n in graph.nodes.values()
                   if n.id not in discovered]
    if unreachable:
        yield Step(visited=list(visited),
                   message="Done. Never reached: " + ", ".join(unreachable)
                           + " - they are in a different component.")
    else:
        yield Step(visited=list(visited),
                   message="Done. Every node was reached.")


def dfs_steps(graph, start_id):
    """Depth-first search from start_id (iterative, explicit stack).

    The stack version is used so the frontier shown on screen is real -
    students can watch nodes being pushed and popped. Neighbours are
    pushed in reverse so the first-drawn neighbour is explored first,
    matching the recursive textbook version.
    """
    if start_id not in graph.nodes:
        return

    stack = [start_id]
    discovered = [start_id]
    visited = []

    yield Step(frontier=list(stack), discovered=list(discovered),
               message=f"Start at {_label(graph, start_id)}. "
                       f"It goes onto the stack.")

    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.append(current)

        fresh = [n for n in graph.neighbours(current)
                 if n not in discovered]
        for n in reversed(fresh):
            discovered.append(n)
            stack.append(n)

        if fresh:
            names = ", ".join(_label(graph, n) for n in fresh)
            msg = (f"Visit {_label(graph, current)}. "
                   f"Push its new neighbours {names} - we dive into "
                   f"{_label(graph, fresh[0])} next.")
        else:
            msg = (f"Visit {_label(graph, current)}. "
                   f"Dead end - backtrack to the stack.")
        yield Step(current=current, frontier=list(stack),
                   discovered=list(discovered), visited=list(visited),
                   message=msg)

    unreachable = [n.label for n in graph.nodes.values()
                   if n.id not in discovered]
    if unreachable:
        yield Step(visited=list(visited),
                   message="Done. Never reached: " + ", ".join(unreachable)
                           + " - they are in a different component.")
    else:
        yield Step(visited=list(visited),
                   message="Done. Every node was reached.")
