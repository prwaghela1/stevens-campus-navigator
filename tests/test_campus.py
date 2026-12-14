"""
test_campus.py
Tests for room-code parsing, the Building/Floor/Room classes, and data loading.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers
"""

import pytest

from campus import Building, Campus, Room, parse_room_code
from data_io import read_table
from errors import DataLoadError, InvalidRoomCodeError, UnknownLocationError, UnknownRoomError


@pytest.mark.parametrize("typed, expected", [
    ("EAS 330", ("EAS", 3, "EAS 330")),
    ("eas330", ("EAS", 3, "EAS 330")),
    ("  gn-204 ", ("GN", 2, "GN 204")),
    ("BC 1104", ("BC", 11, "BC 1104")),
])
def test_parse_room_code_normalises_input(typed, expected):
    """Different ways of typing a room code give the same result."""
    assert parse_room_code(typed) == expected


@pytest.mark.parametrize("bad", ["", "330", "Babbio", "EAS 33", "EAS 330AB"])
def test_parse_room_code_rejects_bad_codes(bad):
    """Malformed codes raise InvalidRoomCodeError, which is also a ValueError."""
    with pytest.raises(InvalidRoomCodeError):
        parse_room_code(bad)
    with pytest.raises(ValueError):
        parse_room_code(bad)


def test_parse_room_code_rejects_non_text():
    """A number instead of text is a TypeError."""
    with pytest.raises(TypeError):
        parse_room_code(330)


def test_campus_loads_all_buildings_and_rooms(campus):
    """The data has 5 buildings and the 39 real classrooms."""
    assert len(campus.buildings) == 5
    assert len(campus) == 39
    assert {"EAS 330", "EAS 229A", "GS 021", "BU 714"} <= campus.all_room_codes()


def test_basement_rooms_are_on_level_0(campus):
    """Gateway South starts at level 0, where 021, 024, and 025 are."""
    gateway_south = campus.building("GS")
    assert sorted(gateway_south.floors) == [0, 1, 2, 3]
    assert {"GS 021", "GS 024", "GS 025"} == set(gateway_south.floors[0].rooms)


def test_rooms_are_placed_on_the_right_floor():
    """Composition: a Building puts each Room on the Floor its number says."""
    building = Building("EAS", "Edwin A. Stevens Hall", 3, 0, 0)
    building.add_room(Room("EAS 330", "EAS_330", 54))
    assert "EAS 330" in building.floors[3]
    assert len(building.floors[2]) == 0
    assert building.find_room("eas 330").capacity == 54


def test_room_on_missing_floor_is_rejected():
    """A room on floor 5 cannot be added to a 3-floor building."""
    building = Building("EAS", "Edwin A. Stevens Hall", 3, 0, 0)
    with pytest.raises(ValueError):
        building.add_room(Room("EAS 501", "EAS_501", 30))


def test_unknown_rooms_and_buildings(campus):
    """Well-formed codes for rooms or buildings that don't exist raise lookup errors."""
    with pytest.raises(UnknownRoomError):
        campus.find_room("EAS 999")
    with pytest.raises(UnknownRoomError):
        campus.find_room("XYZ 101")
    with pytest.raises(UnknownLocationError):
        campus.building("XYZ")


def test_missing_data_file_raises_data_load_error():
    """A missing file becomes a DataLoadError, not a raw FileNotFoundError."""
    with pytest.raises(DataLoadError, match="not found"):
        Campus.from_csv(buildings_file="no_such_file.csv")


def test_missing_column_raises_data_load_error(tmp_path):
    """A CSV without the required columns is rejected with the column name."""
    broken = tmp_path / "rooms.csv"
    broken.write_text("room_code,capacity\nEAS 330,54\n")
    with pytest.raises(DataLoadError, match="node_id"):
        read_table(broken, ("room_code", "node_id", "capacity"))
