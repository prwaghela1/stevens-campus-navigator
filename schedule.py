"""
schedule.py
Class schedules: checking whether back-to-back classes are reachable in time,
and finding free classrooms near a student.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

A schedule file lists one class meeting per row (course, day, start, end,
room_code). The same format is used for a student's own schedule and for the
full list of room bookings.
"""

from datetime import date, datetime, time
from typing import NamedTuple

import pandas as pd

from campus import parse_room_code
from data_io import read_table
from errors import DataLoadError, NoRouteError
from routing import resolve_places, route_between, travel_times_from

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")
TIME_FORMAT = "%H:%M"
TIGHT_MARGIN_MIN = 3  # less spare time than this counts as a tight transition


class Meeting(NamedTuple):
    """One class meeting. Immutable, so a loaded schedule cannot change by accident."""
    course: str
    day: str
    start: time
    end: time
    room_code: str


def parse_time(text):
    """Convert 'HH:MM' text (or a datetime.time) to a datetime.time."""
    if isinstance(text, time):
        return text
    return datetime.strptime(str(text).strip(), TIME_FORMAT).time()


def minutes_between(earlier, later):
    """Return the minutes from one time of day to another (negative if later is earlier)."""
    span = datetime.combine(date.min, later) - datetime.combine(date.min, earlier)
    return span.total_seconds() / 60


def load_meetings(filename):
    """
    Load class meetings from a CSV file.

    Raises:
        DataLoadError: If the file is missing, or a row has an unknown day,
            a time not in HH:MM form, an end before its start, or a bad room code.
    """
    table = read_table(filename, Meeting._fields)
    meetings = []
    for row_number, row in enumerate(table.itertuples(index=False), start=2):
        if row.day not in DAYS:
            raise DataLoadError(f"Row {row_number}: unknown day '{row.day}' (use {', '.join(DAYS)})")
        try:
            start, end = parse_time(row.start), parse_time(row.end)
            _, _, room_code = parse_room_code(row.room_code)
        except ValueError as exc:
            raise DataLoadError(f"Row {row_number} of {filename}: {exc}") from exc
        if end <= start:
            raise DataLoadError(f"Row {row_number}: class ends before it starts")
        meetings.append(Meeting(row.course, row.day, start, end, room_code))
    return meetings


def check_schedule(meetings, campus, graph, accessible_only=False):
    """
    Check every class-to-class transition in a weekly schedule.

    For each pair of consecutive classes on the same day, the fastest route is
    compared with the gap between them.

    Returns:
        pandas.DataFrame: One row per transition with the gap, walking time,
        spare minutes, and a status of 'OK', 'Tight', "Can't make it", or 'No route'.
    """
    rows = []
    for day in DAYS:
        todays = sorted((m for m in meetings if m.day == day), key=lambda m: m.start)
        # zip pairs each class with the one after it.
        for earlier, later in zip(todays, todays[1:]):
            gap = minutes_between(earlier.end, later.start)
            try:
                walk = route_between(campus, graph, earlier.room_code, later.room_code,
                                     accessible_only).minutes
            except NoRouteError:
                walk = float("nan")

            if walk != walk:  # NaN: no route at all
                status = "No route"
            elif walk > gap:
                status = "Can't make it"
            elif gap - walk < TIGHT_MARGIN_MIN:
                status = "Tight"
            else:
                status = "OK"

            rows.append({"day": day,
                         "from": f"{earlier.course} ({earlier.room_code})",
                         "to": f"{later.course} ({later.room_code})",
                         "gap_min": round(gap, 1),
                         "walk_min": round(walk, 1),
                         "spare_min": round(gap - walk, 1),
                         "status": status})
    return pd.DataFrame(rows, columns=["day", "from", "to", "gap_min",
                                       "walk_min", "spare_min", "status"])


def free_rooms(bookings, campus, graph, day, at, near, accessible_only=False):
    """
    List classrooms that are free at a given time, nearest first.

    Args:
        bookings (list[Meeting]): Every class held in the rooms.
        day (str): One of DAYS.
        at (str | time): Time of day, e.g. '10:00'.
        near (str): Where the student is: building, room code, or location id.

    Returns:
        pandas.DataFrame: room, floor, capacity, walk_min, free_until.

    Raises:
        ValueError: If the day or time is invalid.
    """
    if day not in DAYS:
        raise ValueError(f"Unknown day '{day}'; use one of {', '.join(DAYS)}")
    at = parse_time(at)

    todays = [m for m in bookings if m.day == day]
    occupied = {m.room_code for m in todays if m.start <= at < m.end}
    available = campus.all_room_codes() - occupied  # set difference

    origins = resolve_places(campus, graph, near)
    # Fastest time from any of the starting points (e.g. any door of a building).
    times = {}
    for origin in origins:
        for node, seconds in travel_times_from(graph, origin, accessible_only).items():
            times[node] = min(seconds, times.get(node, seconds))

    rows = []
    for code in available:
        room = campus.find_room(code)
        if room.node_id not in times:
            continue  # unreachable right now (closures or stairs only)
        later_starts = [m.start for m in todays if m.room_code == code and m.start > at]
        free_until = min(later_starts).strftime(TIME_FORMAT) if later_starts else "end of day"
        rows.append({"room": code, "floor": room.floor, "capacity": room.capacity,
                     "walk_min": round(times[room.node_id] / 60, 1), "free_until": free_until})

    result = pd.DataFrame(rows, columns=["room", "floor", "capacity", "walk_min", "free_until"])
    return result.sort_values(["walk_min", "room"]).reset_index(drop=True)


if __name__ == "__main__":
    # Self-check: check the sample schedule and list free rooms near Gateway North.
    from campus import Campus
    from graph import CampusGraph

    campus = Campus.from_csv()
    graph = CampusGraph.from_csv()
    print(check_schedule(load_meetings("sample_schedule.csv"), campus, graph).to_string())
    print()
    print(free_rooms(load_meetings("room_bookings.csv"), campus, graph, "Mon", "10:00", "GN").head())
