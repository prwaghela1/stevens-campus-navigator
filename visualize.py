"""
visualize.py
Matplotlib drawings: the campus map, a route on the map, and the schedule check.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

Coordinates are metres from the Babbio Center entrance, laid out from the
walking times between buildings (a schematic, not a surveyed map).
Building outlines are drawn from the positions of the locations inside each
building, so the map updates automatically when the data changes.
"""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

BUILDING_PAD_M = 6
STATUS_COLORS = {"OK": "#2a9d8f", "Tight": "#e9c46a", "Can't make it": "#e76f51", "No route": "#8d99ae"}


def building_bounds(graph):
    """Return {building: (min_x, min_y, max_x, max_y)} from the locations in each building."""
    bounds = {}
    for loc in graph.locations.values():
        if loc.building == "OUTDOOR":
            continue
        x0, y0, x1, y1 = bounds.get(loc.building, (loc.x, loc.y, loc.x, loc.y))
        bounds[loc.building] = (min(x0, loc.x), min(y0, loc.y), max(x1, loc.x), max(y1, loc.y))
    return bounds


def plot_campus(campus, graph, ax=None):
    """
    Draw buildings, outdoor paths, and waypoints.

    Returns:
        matplotlib.axes.Axes: The axes drawn on, so callers can add a route.
    """
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 7))

    # Outdoor paths: draw each outdoor connection once.
    drawn = set()
    for node, connections in graph.adjacency.items():
        for connection in connections:
            pair = frozenset((node, connection.target))
            if connection.mode not in ("outdoor", "bridge") or pair in drawn:
                continue
            drawn.add(pair)
            a, b = graph.location(node), graph.location(connection.target)
            closed = pair in graph.closed
            ax.plot([a.x, b.x], [a.y, b.y], color="#c0392b" if closed else "#b8b8b8",
                    linestyle=":" if closed else "-", linewidth=1.5, zorder=1)

    for code, (x0, y0, x1, y1) in building_bounds(graph).items():
        ax.add_patch(Rectangle((x0 - BUILDING_PAD_M, y0 - BUILDING_PAD_M),
                               x1 - x0 + 2 * BUILDING_PAD_M, y1 - y0 + 2 * BUILDING_PAD_M,
                               facecolor="#e8eef5", edgecolor="#5a6f8a", linewidth=1.2, zorder=2))
        # Building code inside the outline; the full name is in the campus summary.
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, campus.building(code).code, ha="center",
                va="center", fontsize=10, fontweight="bold", color="#2c3e50", zorder=9,
                bbox={"facecolor": "#e8eef5", "edgecolor": "none", "alpha": 0.85, "pad": 1})

    outdoor = [loc for loc in graph.locations.values() if loc.kind == "outdoor"]
    ax.scatter([loc.x for loc in outdoor], [loc.y for loc in outdoor], s=14, color="#7f8c8d", zorder=3)
    for loc in outdoor:
        ax.annotate(loc.label, (loc.x, loc.y), xytext=(-4, 5), textcoords="offset points",
                    ha="right", fontsize=7, color="#7f8c8d")

    ax.set_aspect("equal")
    ax.margins(0.12)
    # Positions come from the walking times between buildings, so the map is a schematic
    # layout of how far apart buildings are, not a surveyed map.
    ax.set_xlabel("metres (layout from walking times)")
    ax.set_ylabel("metres")
    ax.grid(alpha=0.2)
    return ax


def plot_route(route, campus, graph, ax=None, title=None):
    """Draw the campus with a route on top: green start, red end, floor changes marked."""
    ax = plot_campus(campus, graph, ax)
    points = np.array([graph.position(node)[:2] for node in route.path])
    ax.plot(points[:, 0], points[:, 1], color="#1d6fd6", linewidth=3, zorder=6)
    ax.scatter(*points[0], s=90, color="#2a9d8f", edgecolor="white", zorder=10, label="Start")
    ax.scatter(*points[-1], s=90, color="#e63946", edgecolor="white", zorder=10, label="End")

    # Collect the floor changes in each building, e.g. {'BC': ['1→2', '2→4']}.
    floors = [graph.location(node).floor for node in route.path]
    indoor = [graph.location(node).kind != "outdoor" for node in route.path]
    changes = {}
    i = 1
    while i < len(floors):
        if floors[i] != floors[i - 1] and indoor[i] and indoor[i - 1]:
            first = i - 1
            # Skip ahead to the last floor of this run of stairs or elevator legs.
            while i + 1 < len(floors) and floors[i + 1] != floors[i] and indoor[i + 1]:
                i += 1
            building = graph.location(route.path[i]).building
            changes.setdefault(building, []).append(f"{floors[first]}→{floors[i]}")
        i += 1

    # One label per building, to the right of its outline.
    bounds = building_bounds(graph)
    for building, steps in changes.items():
        x0, y0, x1, y1 = bounds[building]
        ax.text(x1 + BUILDING_PAD_M + 3, (y0 + y1) / 2, "floors " + ", ".join(steps),
                fontsize=8, color="#1d6fd6", va="center", zorder=9,
                bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.8, "pad": 1})

    from routing import format_duration  # local import keeps visualize usable on its own
    start, end = graph.location(route.start).label, graph.location(route.end).label
    ax.set_title(title or f"{start} → {end}  ({format_duration(route.total_seconds)})", fontsize=11)
    ax.legend(loc="lower left", fontsize=8)
    return ax


def plot_schedule_check(check, ax=None):
    """Bar chart of each class transition: walking time against the gap between classes."""
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 0.6 * max(len(check), 2) + 1.2))
    # Course names only, e.g. 'Tue: EE 595 -> MA 540' (the room is in brackets in the table).
    labels = [f"{day}: {start.split(' (')[0]} → {end.split(' (')[0]}"
              for day, start, end in zip(check["day"], check["from"], check["to"])]
    y = np.arange(len(check))
    ax.barh(y, check["gap_min"], color="#edf2f4", edgecolor="#8d99ae", label="Gap between classes")
    ax.barh(y, check["walk_min"], height=0.45,
            color=[STATUS_COLORS.get(status, "#8d99ae") for status in check["status"]],
            label="Walking time")
    for yi, status in zip(y, check["status"]):
        ax.text(0.2, yi, status, va="center", fontsize=8, color="#1b1b1b")
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("minutes")
    ax.set_title("Can you make it to your next class?", fontsize=11)
    ax.legend(loc="lower right", fontsize=8)
    return ax


if __name__ == "__main__":
    # Self-check: save a map of a sample route to output/route_map.png.
    from campus import Campus
    from data_io import OUTPUT_DIR
    from graph import CampusGraph
    from routing import route_between

    campus = Campus.from_csv()
    graph = CampusGraph.from_csv()
    plot_route(route_between(campus, graph, "BU 714", "GN 213"), campus, graph)
    OUTPUT_DIR.mkdir(exist_ok=True)
    plt.savefig(OUTPUT_DIR / "route_map.png", dpi=120, bbox_inches="tight")
    print("Saved", OUTPUT_DIR / "route_map.png")
