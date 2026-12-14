"""
graph.py
The walkable campus as a weighted graph of locations and connections.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

Nodes are locations (entrances, hallways, stairwells, elevators, classrooms,
and outdoor waypoints). Edges are connections weighted by walking time in
seconds. Connections can be closed temporarily (construction, a locked door)
and routes are recomputed around them.
"""

from collections import deque
from typing import NamedTuple

import numpy as np

from data_io import read_table
from errors import UnknownLocationError

FLOOR_HEIGHT_M = 4.0     # vertical distance between floors, used for 3D distances
MAX_SPEED_M_PER_S = 3.0  # faster than any real walk, so the A* estimate never overshoots


class Location(NamedTuple):
    """One place on campus. A NamedTuple is immutable, like a plain tuple."""
    node_id: str
    building: str
    floor: int
    kind: str
    label: str
    x: float
    y: float


class Connection(NamedTuple):
    """A one-way view of a connection from some location to `target`."""
    target: str
    seconds: float
    mode: str         # walk, stairs, elevator, bridge, or outdoor
    accessible: bool  # False for stairs


class CampusGraph:
    """Weighted graph of campus locations, stored as an adjacency list."""

    def __init__(self):
        """Create an empty graph; use CampusGraph.from_csv() to load the campus."""
        self.locations = {}  # node id -> Location
        self.adjacency = {}  # node id -> list[Connection]
        self.closed = set()  # frozenset({a, b}) for every closed connection

    @classmethod
    def from_csv(cls, locations_file="locations.csv", connections_file="connections.csv"):
        """
        Build the graph from the locations and connections CSV files.

        Raises:
            DataLoadError: If a file is missing or malformed.
            UnknownLocationError: If a connection names a location that does not exist.
        """
        graph = cls()
        locations = read_table(locations_file, Location._fields)
        for row in locations.itertuples(index=False):
            graph.add_location(Location(row.node_id, row.building, int(row.floor),
                                        row.kind, row.label, float(row.x), float(row.y)))

        connections = read_table(connections_file,
                                 ("from_node", "to_node", "seconds", "mode", "accessible"))
        for row in connections.itertuples(index=False):
            graph.add_connection(row.from_node, row.to_node, row.seconds,
                                 row.mode, bool(row.accessible))
        return graph

    def add_location(self, location):
        """Add a Location as a node with no connections yet."""
        self.locations[location.node_id] = location
        self.adjacency.setdefault(location.node_id, [])

    def add_connection(self, a, b, seconds, mode="walk", accessible=True):
        """
        Connect two locations in both directions.

        Raises:
            UnknownLocationError: If either location is not in the graph.
            ValueError: If the walking time is not a positive number.
        """
        self.location(a)
        self.location(b)
        seconds = float(seconds)
        if seconds <= 0:
            raise ValueError(f"Connection {a} - {b} must take a positive time, got {seconds}")
        self.adjacency[a].append(Connection(b, seconds, mode, accessible))
        self.adjacency[b].append(Connection(a, seconds, mode, accessible))

    def location(self, node_id):
        """
        Return the Location for a node id.

        Raises:
            UnknownLocationError: If the id is not in the graph.
        """
        try:
            return self.locations[node_id]
        except KeyError:
            raise UnknownLocationError(f"Unknown location '{node_id}'") from None

    def neighbors(self, node_id, accessible_only=False):
        """
        Yield the open connections leaving a location (generator).

        Args:
            node_id (str): Location to start from.
            accessible_only (bool): Skip stairs when True (elevator-only routing).
        """
        for connection in self.adjacency[node_id]:
            if frozenset((node_id, connection.target)) in self.closed:
                continue
            if accessible_only and not connection.accessible:
                continue
            yield connection

    def connection(self, a, b):
        """Return the Connection from a to b, or raise LookupError if they are not adjacent."""
        for connection in self.adjacency[a]:
            if connection.target == b:
                return connection
        raise LookupError(f"{a} and {b} are not directly connected")

    def close_connection(self, a, b):
        """Mark the connection between a and b as closed (e.g. construction)."""
        self.connection(a, b)
        self.closed.add(frozenset((a, b)))

    def reopen_all(self):
        """Reopen every closed connection."""
        self.closed.clear()

    def position(self, node_id):
        """Return the location's 3D position in metres as a NumPy array."""
        loc = self.location(node_id)
        return np.array([loc.x, loc.y, loc.floor * FLOOR_HEIGHT_M])

    def estimate_seconds(self, a, b):
        """
        Lower-bound estimate of the walking time between two locations.

        Uses the straight-line 3D distance at a speed faster than anyone walks,
        so the estimate is never larger than the real time. A* needs that
        guarantee to return the true shortest route.
        """
        return float(np.linalg.norm(self.position(a) - self.position(b))) / MAX_SPEED_M_PER_S

    def entrances(self, building):
        """Return the node ids of a building's entrances (list comprehension)."""
        found = [loc.node_id for loc in self.locations.values()
                 if loc.building == building.upper() and loc.kind == "entrance"]
        if not found:
            raise UnknownLocationError(f"No entrances found for building '{building}'")
        return found

    def reachable_from(self, start, accessible_only=False):
        """
        Return the set of locations reachable from start (breadth-first search).

        A deque is used as a FIFO queue: locations are explored in the order
        they are discovered.
        """
        self.location(start)
        visited = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for connection in self.neighbors(current, accessible_only):
                if connection.target not in visited:
                    visited.add(connection.target)
                    queue.append(connection.target)
        return visited

    def __len__(self):
        """Return the number of locations."""
        return len(self.locations)

    def __contains__(self, node_id):
        """Support `'EAS_330' in graph`."""
        return node_id in self.locations

    def __str__(self):
        """Return a one-line summary of the graph."""
        edges = sum(len(edges) for edges in self.adjacency.values()) // 2
        return (f"CampusGraph: {len(self)} locations, {edges} connections, "
                f"{len(self.closed)} closed")


if __name__ == "__main__":
    # Self-check: load the graph and confirm every location can be reached.
    graph = CampusGraph.from_csv()
    print(graph)
    print("Reachable from Babbio entrance:", len(graph.reachable_from(graph.entrances("BC")[0])), "of", len(graph))
