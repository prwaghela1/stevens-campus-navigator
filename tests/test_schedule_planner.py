"""
test_schedule_planner.py
Tests for the schedule check, the free-room finder, and the room-check planner.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers
"""

import pytest

from errors import DataLoadError
from planner import plan_room_check
from schedule import check_schedule, free_rooms, load_meetings


def test_schedule_check_flags_impossible_and_ok(campus, graph, schedule):
    """5 minutes from Babbio 304 to Gateway North 204 is too short; same-building changes are OK."""
    check = check_schedule(schedule, campus, graph)
    status = dict(zip(check["from"] + " -> " + check["to"], check["status"]))
    assert status["CS 583 (BC 304) -> AAI 551 (GN 204)"] == "Can't make it"
    assert status["MA 541 (EAS 229A) -> MA 576 (EAS 230)"] == "OK"
    assert status["CS 559 (GS 021) -> CPE 551 (GS 121)"] == "OK"


def test_free_rooms_excludes_booked_rooms(campus, graph, bookings):
    """BC 304 has CS 583 from 9:00 to 10:15 on Monday, so it is not free at 10:00; nearest first."""
    table = free_rooms(bookings, campus, graph, "Mon", "10:00", "GN")
    assert "BC 304" not in set(table["room"])
    assert list(table["walk_min"]) == sorted(table["walk_min"])


def test_free_rooms_reports_when_a_room_is_needed_next(campus, graph, bookings):
    """GN 204 is free at 10:00 until AAI 551 starts there at 10:20."""
    table = free_rooms(bookings, campus, graph, "Mon", "10:00", "GN").set_index("room")
    assert table.loc["GN 204", "free_until"] == "10:20"


def test_free_rooms_rejects_bad_day(campus, graph, bookings):
    """An unknown day name is a ValueError."""
    with pytest.raises(ValueError):
        free_rooms(bookings, campus, graph, "Someday", "10:00", "GN")


def test_bad_time_in_schedule_file(tmp_path):
    """A time that isn't HH:MM is reported with its row number."""
    bad = tmp_path / "schedule.csv"
    bad.write_text("course,day,start,end,room_code\nCS 583,Mon,9.30am,10:45,GN 204\n")
    with pytest.raises(DataLoadError, match="Row 2"):
        load_meetings(bad)


def test_room_check_visits_every_room_once(campus, graph):
    """The plan covers each room exactly once and is no slower than the listed order."""
    rooms = ["GN 204", "BC 210", "EAS 222", "bu430", "BU 430"]  # duplicate, different spelling
    plan = plan_room_check(campus, graph, "BC", rooms)
    assert sorted(plan.order) == ["BC 210", "BU 430", "EAS 222", "GN 204"]
    assert plan.route.total_seconds <= plan.listed_seconds
    assert plan.route.start in ("BC_ENT_INSIDE", "BC_ENT_RIVER")


def test_room_check_needs_rooms(campus, graph):
    """An empty room list is rejected."""
    with pytest.raises(ValueError):
        plan_room_check(campus, graph, "BC", [])
