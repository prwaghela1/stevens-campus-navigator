"""
routing.py
Shortest-path search over the campus graph and the Route object it returns.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

shortest_route() uses the A* algorithm: Dijkstra's algorithm plus a
straight-line time estimate that steers the search toward the goal.
Route turns the list of locations into turn-by-turn directions and supports
`+` to join two routes end to end.
"""

import heapq
import math

import numpy as np

from errors import NoRouteError

VERTICAL_MODES = ("stairs", "elevator")


def format_duration(seconds):
    """Format seconds as '45 s' or '3 min 20 s'."""
    seconds = int(round(seconds))
    if seconds < 60:
        return f"{seconds} s"
    minutes, rest = divmod(seconds, 60)
    return f"{minutes} min {rest} s" if rest else f"{minutes} min"


class Route:
    """An ordered walk through campus locations, with times and directions."""

    def __init__(self, graph, path, accessible_only=False):
        """
        Create a route along an existing path.

        Args:
            graph (CampusGraph): Graph the path belongs to.
            path (list[str]): Location ids, from start to end.
            accessible_only (bool): True if the route was planned without stairs.

        Raises:
            ValueError: If the path is empty.
            LookupError: If two consecutive locations are not connected.
        """
        if not path:
            raise ValueError("A route needs at least one location")
        self.graph = graph
        self.path = list(path)
        self.accessible_only = accessible_only
        # One leg per pair of consecutive locations; zip pairs each node with the next.
        self.legs = [graph.connection(a, b) for a, b in zip(self.path, self.path[1:])]

    @property
    def start(self):
        """Id of the first location."""
        return self.path[0]

    @property
    def end(self):
        """Id of the last location."""
        return self.path[-1]

    @property
    def total_seconds(self):
        """Total walking time in seconds."""
        return sum(leg.seconds for leg in self.legs)

    @property
    def minutes(self):
        """Total walking time in minutes."""
        return self.total_seconds / 60

    @property
    def distance_m(self):
        """Approximate horizontal distance walked, in metres."""
        if len(self.path) < 2:
            return 0.0
        points = np.array([self.graph.position(node)[:2] for node in self.path])
        return float(np.linalg.norm(np.diff(points, axis=0), axis=1).sum())

    @property
    def floors_climbed(self):
        """Number of floors gone up along the route."""
        floors = [self.graph.location(node).floor for node in self.path]
        return sum(max(0, b - a) for a, b in zip(floors, floors[1:])
                   if a > 0 and b > 0)  # floor 0 marks outdoor points

    def directions(self):
        """
        Yield one human-readable instruction at a time (generator).

        Consecutive legs are grouped so the directions read naturally:
        all stair or elevator legs become one 'take the stairs up' step, and
        consecutive outdoor legs become one 'walk outside' step.
        """
        loc = self.graph.location
        i = 0
        while i < len(self.legs):
            leg = self.legs[i]
            here, there = loc(self.path[i]), loc(self.path[i + 1])

            next_is_vertical = i + 1 < len(self.legs) and self.legs[i + 1].mode in VERTICAL_MODES
            if leg.mode == "walk" and there.kind in VERTICAL_MODES and next_is_vertical:
                # Fold walking into the stairwell, riding up/down, and stepping out into one step.
                mode = self.legs[i + 1].mode
                j = i + 1
                while j < len(self.legs) and self.legs[j].mode == mode:
                    j += 1
                if j < len(self.legs) and self.legs[j].mode == "walk":
                    j += 1
                seconds = sum(step.seconds for step in self.legs[i:j])
                arrive = loc(self.path[j])
                way = "up" if arrive.floor > here.floor else "down"
                what = "stairs" if mode == "stairs" else "elevator"
                text = f"Take the {what} {way} from floor {here.floor} to floor {arrive.floor}"
                i = j
            elif leg.mode == "outdoor":
                j = i
                while j < len(self.legs) and self.legs[j].mode == "outdoor":
                    j += 1
                seconds = sum(step.seconds for step in self.legs[i:j])
                via = [loc(node).label for node in self.path[i + 1:j]]
                text = f"Walk outside to the {loc(self.path[j]).label}"
                if via:
                    text += f", passing {', '.join(via)}"
                i = j
            else:
                seconds = leg.seconds
                if leg.mode == "bridge":
                    text = f"Cross the skybridge into the {there.label}"
                elif there.kind == "room":
                    text = f"Walk down the hall to {there.label}"
                elif here.kind == "room":
                    text = f"Leave {here.label} into the {there.label}"
                elif there.kind == "entrance":
                    text = f"Exit through the {there.label}"
                elif here.kind == "entrance":
                    text = f"Enter through the {here.label}"
                else:
                    text = f"Continue to the {there.label}"
                i += 1
            yield f"{text} ({format_duration(seconds)})"

    def report_lines(self):
        """Return the route as a list of text lines for saving to a file."""
        return str(self).splitlines()

    def __str__(self):
        """Return a summary line followed by numbered directions."""
        start = self.graph.location(self.start).label
        end = self.graph.location(self.end).label
        mode = ", elevator only" if self.accessible_only else ""
        lines = [f"Route from {start} to {end}{mode}",
                 f"Total: {format_duration(self.total_seconds)}, about "
                 f"{self.distance_m:.0f} m walked, {self.floors_climbed} floor(s) up"]
        lines += [f"  {number}. {step}" for number, step in enumerate(self.directions(), start=1)]
        if not self.legs:
            lines.append("  You are already there.")
        return "\n".join(lines)

    def __repr__(self):
        """Return a compact developer representation."""
        return f"Route({self.start!r} -> {self.end!r}, {self.total_seconds:.0f}s, {len(self)} legs)"

    def __len__(self):
        """Return the number of legs (connections walked)."""
        return len(self.legs)

    def __add__(self, other):
        """
        Join two routes end to end: (A to B) + (B to C) gives A to C via B.

        Raises:
            ValueError: If the second route does not start where the first ends.
        """
        if not isinstance(other, Route):
            return NotImplemented
        if self.end != other.start:
            raise ValueError(f"Cannot join routes: first ends at {self.end}, "
                             f"second starts at {other.start}")
        return Route(self.graph, self.path + other.path[1:],
                     self.accessible_only and other.accessible_only)

    def __eq__(self, other):
        """Two routes are equal when they visit the same locations in the same order."""
        if not isinstance(other, Route):
            return NotImplemented
        return self.path == other.path


def rebuild_path(came_from, node):
    """
    Rebuild the path that ends at node by following came_from back to the start.

    Recursive: the path to node is the path to its predecessor, plus node.
    """
    if node not in came_from:
        return [node]
    return rebuild_path(came_from, came_from[node]) + [node]


def shortest_route(graph, start, goal, accessible_only=False):
    """
    Find the fastest route between two locations with the A* algorithm.

    Args:
        graph (CampusGraph): The campus graph.
        start (str): Starting location id.
        goal (str): Destination location id.
        accessible_only (bool): Avoid stairs (elevator-only route) when True.

    Returns:
        Route: The fastest route.

    Raises:
        UnknownLocationError: If start or goal is not in the graph.
        NoRouteError: If the goal cannot be reached (closures or stairs only).
    """
    graph.location(start)
    graph.location(goal)

    best_time = {start: 0.0}
    came_from = {}
    finished = set()
    # Priority queue of (time so far + estimate to goal, time so far, location).
    frontier = [(graph.estimate_seconds(start, goal), 0.0, start)]

    while frontier:
        _, elapsed, node = heapq.heappop(frontier)
        if node == goal:
            return Route(graph, rebuild_path(came_from, goal), accessible_only)
        if node in finished:
            continue  # an older, slower entry for a location already settled
        finished.add(node)

        for connection in graph.neighbors(node, accessible_only):
            arrival = elapsed + connection.seconds
            if arrival < best_time.get(connection.target, math.inf):
                best_time[connection.target] = arrival
                came_from[connection.target] = node
                estimate = arrival + graph.estimate_seconds(connection.target, goal)
                heapq.heappush(frontier, (estimate, arrival, connection.target))

    mode = " without stairs" if accessible_only else ""
    raise NoRouteError(f"No route{mode} from {graph.location(start).label} "
                       f"to {graph.location(goal).label}")


def travel_times_from(graph, start, accessible_only=False):
    """
    Return the fastest walking time in seconds from start to every reachable location.

    This is Dijkstra's algorithm without a goal, used when many destinations
    are compared at once (free rooms, room-check planning).
    """
    graph.location(start)
    times = {start: 0.0}
    frontier = [(0.0, start)]
    while frontier:
        elapsed, node = heapq.heappop(frontier)
        if elapsed > times[node]:
            continue
        for connection in graph.neighbors(node, accessible_only):
            arrival = elapsed + connection.seconds
            if arrival < times.get(connection.target, math.inf):
                times[connection.target] = arrival
                heapq.heappush(frontier, (arrival, connection.target))
    return times


def resolve_places(campus, graph, place):
    """
    Turn what a user typed into candidate location ids.

    Accepts a location id ('BC_ENT'), a building code ('EAS', every entrance
    is a candidate), or a room code ('eas 330').

    Raises:
        TypeError: If place is not a string.
        InvalidRoomCodeError / UnknownRoomError / UnknownLocationError: If it matches nothing.
    """
    if not isinstance(place, str):
        raise TypeError(f"Place must be text, got {type(place).__name__}")
    text = place.strip()
    if text in graph:
        return [text]
    if text.isalpha():
        campus.building(text)  # raises UnknownLocationError for unknown codes
        return graph.entrances(text)
    return [campus.find_room(text).node_id]


def route_between(campus, graph, origin, destination, accessible_only=False):
    """
    Return the fastest route between two places a user typed.

    When a building is given, every entrance is tried and the fastest is used,
    so 'BC' to 'EAS' picks whichever EAS door is quicker.

    Raises:
        NoRouteError: If no candidate pair is connected.
    """
    best = None
    for start in resolve_places(campus, graph, origin):
        for goal in resolve_places(campus, graph, destination):
            try:
                route = shortest_route(graph, start, goal, accessible_only)
            except NoRouteError:
                continue
            if best is None or route.total_seconds < best.total_seconds:
                best = route
    if best is None:
        mode = " without stairs" if accessible_only else ""
        raise NoRouteError(f"No route{mode} from {origin} to {destination}")
    return best


if __name__ == "__main__":
    # Self-check: plan a sample route and print the directions.
    from campus import Campus
    from graph import CampusGraph

    campus = Campus.from_csv()
    graph = CampusGraph.from_csv()
    print(route_between(campus, graph, "BC", "EAS 330"))
    print()
    print(route_between(campus, graph, "BC", "EAS 330", accessible_only=True))
