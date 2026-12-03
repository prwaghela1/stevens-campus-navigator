"""
errors.py
Custom exceptions used across the Stevens Campus Navigator.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

Each error subclasses the closest built-in exception, so callers can catch
either the specific navigator error or the general Python one
(for example, InvalidRoomCodeError is also a ValueError).
"""


class NavigatorError(Exception):
    """Base class for every error raised by the navigator."""


class DataLoadError(NavigatorError, OSError):
    """Raised when a data file is missing, unreadable, or has the wrong columns."""


class InvalidRoomCodeError(NavigatorError, ValueError):
    """Raised when a room code is not in the form BUILDING NUMBER (e.g., 'EAS 330')."""


class UnknownRoomError(NavigatorError, LookupError):
    """Raised when a room code is well formed but the room is not in the campus data."""


class UnknownLocationError(NavigatorError, LookupError):
    """Raised when a location id or building code is not in the campus graph."""


class NoRouteError(NavigatorError):
    """Raised when no path exists between two locations (e.g., closures, stairs only)."""


if __name__ == "__main__":
    # Quick self-check: show the hierarchy so the relationships are easy to see.
    for error_class in (DataLoadError, InvalidRoomCodeError, UnknownRoomError,
                        UnknownLocationError, NoRouteError):
        parents = ", ".join(base.__name__ for base in error_class.__bases__)
        print(f"{error_class.__name__:22s} -> {parents}")
