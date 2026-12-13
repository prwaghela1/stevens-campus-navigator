"""Tests for letter-suffix room codes and buildings with basement floors."""

from campus import Building, Room, parse_room_code


def test_letter_suffix_room():
    """EAS 229A is on floor 2, and lowercase input is normalized."""
    assert parse_room_code("eas 229a") == ("EAS", 2, "EAS 229A")


def test_basement_room_code():
    """GS 021 is on floor 0."""
    assert parse_room_code("GS 021") == ("GS", 0, "GS 021")


def test_building_with_basement():
    """A building starting at floor 0 accepts a basement room."""
    building = Building("GS", "Gateway South", 4, 0, 0, lowest_floor=0)
    building.add_room(Room("GS 021", "GS_021", 42))
    assert sorted(building.floors) == [0, 1, 2, 3]
    assert building.find_room("gs021").capacity == 42
