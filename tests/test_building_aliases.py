
"""
test_building_aliases.py
Tests for typing full building names instead of building codes.

Project: Stevens Campus Navigator
Course: AAI/CPE/EE 551, Fall 2026
Stevens Institute of Technology
"""

import pytest

from campus import expand_building_alias, parse_room_code


@pytest.mark.parametrize("typed, expected", [
    ("Babbio 104", ("BC", 1, "BC 104")),
    ("babbio center 122", ("BC", 1, "BC 122")),
    ("Edwin A. Stevens 229A", ("EAS", 2, "EAS 229A")),
    ("Gateway South 021", ("GS", 0, "GS 021")),
])
def test_full_building_names(typed, expected):
    """Full building names give the same result as their codes."""
    assert parse_room_code(typed) == expected


def test_codes_are_left_alone():
    """A code that is already short is not changed."""
    assert expand_building_alias("EAS 330") == "EAS 330"
