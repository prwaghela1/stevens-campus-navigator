"""
test_routing.py
Tests for the campus graph, shortest-path search, and the Route class.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers
"""

import pytest

from errors import NoRouteError, UnknownLocationError
from routing import (Route, format_duration, rebuild_path, route_between,
                     shortest_route, travel_times_from)


def test_known_route_time(campus, graph):
    """Babbio to EAS 330: 145 s outside, 15 s to the hallway, 54 s up the stairs, 10 s to the room."""
    route = route_between(campus, graph, "BC", "EAS 330")
    assert route.total_seconds == pytest.approx(224)
    assert route.start == "BC_ENT_INSIDE" and route.end == "EAS_330"
    assert route.floors_climbed == 2


def test_astar_matches_full_dijkstra(campus, graph):
    """A* returns the true fastest time for every pair of the 39 classrooms."""
    nodes = [campus.find_room(code).node_id for code in sorted(campus.all_room_codes())]
    for start in nodes:
        exact = travel_times_from(graph, start)
        for goal in nodes:
            assert shortest_route(graph, start, goal).total_seconds == pytest.approx(exact[goal])


def test_elevator_only_route_avoids_stairs(graph):
    """Accessible routes use no stairs and are never faster than the unrestricted route."""
    normal = shortest_route(graph, "BU_714", "GN_213")
    accessible = shortest_route(graph, "BU_714", "GN_213", accessible_only=True)
    assert any(leg.mode == "stairs" for leg in normal.legs)
    assert all(leg.mode != "stairs" for leg in accessible.legs)
    assert accessible.total_seconds >= normal.total_seconds


def test_basement_route_counts_floors(graph):
    """From level 0 in Gateway South up to floor 2 in Gateway North is two floors up, over the bridge."""
    route = shortest_route(graph, "GS_021", "GN_213")
    assert route.floors_climbed == 2
    assert any(leg.mode == "bridge" for leg in route.legs)


def test_closures_reroute_then_block(graph):
    """Closing the bridge forces an outdoor route; closing every way in raises NoRouteError."""
    via_bridge = shortest_route(graph, "GN_204", "GS_216")
    assert any(leg.mode == "bridge" for leg in via_bridge.legs)

    graph.close_connection("GN_2_HALL", "GS_2_HALL")
    outside = shortest_route(graph, "GN_204", "GS_216")
    assert any(leg.mode == "outdoor" for leg in outside.legs)
    assert outside.total_seconds > via_bridge.total_seconds

    graph.close_connection("GS_ENT", "GS_1_HALL")
    with pytest.raises(NoRouteError):
        shortest_route(graph, "GN_204", "GS_216")


def test_unknown_location_raises(graph):
    """Asking for a location that doesn't exist raises UnknownLocationError."""
    with pytest.raises(UnknownLocationError):
        shortest_route(graph, "BC_ENT_INSIDE", "NOWHERE")


def test_invalid_connection_time_rejected(graph):
    """Connections must take a positive amount of time."""
    with pytest.raises(ValueError):
        graph.add_connection("BC_ENT_INSIDE", "BU_ENT", -5)


def test_route_addition_and_length(graph):
    """Route + Route joins at the shared location; mismatched routes can't be joined."""
    first = shortest_route(graph, "BC_122", "BC_ENT_INSIDE")
    second = shortest_route(graph, "BC_ENT_INSIDE", "EAS_ENT")
    joined = first + second
    assert joined.start == "BC_122" and joined.end == "EAS_ENT"
    assert len(joined) == len(first) + len(second)
    assert joined.total_seconds == pytest.approx(first.total_seconds + second.total_seconds)
    with pytest.raises(ValueError):
        second + first  # second ends at EAS_ENT, first starts at BC_122


def test_route_equality_and_text(graph):
    """Routes with the same path are equal, and str() lists numbered directions."""
    a = shortest_route(graph, "BC_ENT_INSIDE", "EAS_330")
    b = Route(graph, a.path)
    assert a == b
    text = str(a)
    assert text.startswith("Route from Babbio Center Inside entrance to EAS 330")
    assert "1. " in text and "stairs" in text


def test_rebuild_path_follows_predecessors():
    """The recursive path rebuild walks back to the start."""
    came_from = {"B": "A", "C": "B", "D": "C"}
    assert rebuild_path(came_from, "D") == ["A", "B", "C", "D"]
    assert rebuild_path(came_from, "A") == ["A"]


@pytest.mark.parametrize("seconds, text", [(45, "45 s"), (60, "1 min"), (224, "3 min 44 s")])
def test_format_duration(seconds, text):
    """Durations read naturally."""
    assert format_duration(seconds) == text
