"""
planner.py
Room-check planner: the order to visit a list of classrooms with the least walking.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

Campus staff who check classrooms on a schedule usually get a list of rooms
to visit in an hour. The planner orders the list with a nearest-neighbour
strategy (always walk to the closest unvisited room next), then builds the
full route and reports how much time it saves over the order given.
"""

from collections import deque
from typing import NamedTuple

from errors import NoRouteError
from routing import Route, resolve_places, shortest_route, travel_times_from


class RoomCheckPlan(NamedTuple):
    """Result of planning a room check."""
    order: list           # room codes in the order to visit them
    route: Route          # full walking route through every room
    listed_seconds: float # time if the rooms were visited in the order given

    @property
    def saved_seconds(self):
        """Seconds saved compared with visiting rooms in the listed order."""
        return self.listed_seconds - self.route.total_seconds


def build_tour(graph, start, stops, accessible_only=False):
    """
    Join shortest routes through a sequence of locations into one Route.

    The stops wait in a FIFO queue (deque) and are taken off the front one at
    a time, so the route follows the planned order exactly.
    """
    queue = deque(stops)
    tour = Route(graph, [start], accessible_only)
    while queue:
        next_stop = queue.popleft()
        tour = tour + shortest_route(graph, tour.end, next_stop, accessible_only)  # Route.__add__
    return tour


def plan_room_check(campus, graph, start, room_codes, accessible_only=False,
                    return_to_start=False):
    """
    Plan the order to check a list of classrooms.

    Args:
        start (str): Starting place (building, room code, or location id).
        room_codes (list[str]): Rooms to check, in any order; duplicates are ignored.
        accessible_only (bool): Avoid stairs.
        return_to_start (bool): Finish back at the starting point.

    Returns:
        RoomCheckPlan: Visit order, full route, and the time for the listed order.

    Raises:
        ValueError: If no rooms are given.
        NoRouteError: If a room cannot be reached.
    """
    if not room_codes:
        raise ValueError("Give at least one room to check")

    # Normalise codes ('eas330' -> 'EAS 330') and drop duplicates, keeping order.
    found = (campus.find_room(code) for code in room_codes)  # generator expression
    rooms = list({room.code: room for room in found}.values())  # dict comprehension
    start_node = resolve_places(campus, graph, start)[0]

    remaining = {room.node_id: room.code for room in rooms}
    order, current = [], start_node
    while remaining:
        times = travel_times_from(graph, current, accessible_only)
        reachable = {node: times[node] for node in remaining if node in times}
        if not reachable:
            raise NoRouteError(f"Cannot reach: {', '.join(remaining.values())}")
        current = min(reachable, key=reachable.get)
        order.append(remaining.pop(current))

    node_of = {room.code: room.node_id for room in rooms}
    planned_stops = [node_of[code] for code in order]
    listed_stops = [room.node_id for room in rooms]
    if return_to_start:
        planned_stops.append(start_node)
        listed_stops.append(start_node)

    route = build_tour(graph, start_node, planned_stops, accessible_only)
    listed = build_tour(graph, start_node, listed_stops, accessible_only)
    return RoomCheckPlan(order, route, listed.total_seconds)


if __name__ == "__main__":
    # Self-check: plan a morning round through rooms spread across campus.
    from campus import Campus
    from graph import CampusGraph
    from routing import format_duration

    campus = Campus.from_csv()
    graph = CampusGraph.from_csv()
    plan = plan_room_check(campus, graph, "BC",
                           ["GN 303", "BC 210", "EAS 222", "BC 430", "GS 116", "EAS 330"])
    print("Order:", " -> ".join(plan.order))
    print("Time:", format_duration(plan.route.total_seconds),
          "| saved", format_duration(plan.saved_seconds), "vs. the listed order")
