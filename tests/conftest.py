"""
conftest.py
Shared Pytest fixtures: the campus, graph, and schedules loaded from the data files.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers
"""

import pytest

from campus import Campus
from graph import CampusGraph
from schedule import load_meetings


@pytest.fixture(scope="session")
def campus():
    """Campus loaded once for the whole test run (tests never modify it)."""
    return Campus.from_csv()


@pytest.fixture
def graph():
    """A fresh graph for every test, because some tests close connections."""
    return CampusGraph.from_csv()


@pytest.fixture(scope="session")
def schedule():
    """The sample student schedule."""
    return load_meetings("sample_schedule.csv")


@pytest.fixture(scope="session")
def bookings():
    """Every class held in the rooms."""
    return load_meetings("room_bookings.csv")
