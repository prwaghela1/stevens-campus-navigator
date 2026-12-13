"""
campus.py
The physical campus: buildings, the floors inside them, and the rooms on each floor.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

The classes use composition: a Campus holds Building objects, a Building holds
Floor objects, and a Floor holds Room objects. Room codes typed by a user
("eas330", "EAS-330", "EAS 330") are normalised by parse_room_code().
"""

import re

from data_io import read_table
from errors import InvalidRoomCodeError, UnknownLocationError, UnknownRoomError



# Full building names mapped to their abbreviated building codes.
BUILDING_ALIASES = {
    "BABBIO CENTER": "BC",
    "BABBIO": "BC",
    "BURCHARD": "BU",
    "EDWIN A. STEVENS": "EAS",
    "EDWIN A STEVENS": "EAS",
    "GATEWAY NORTH": "GN",
    "GATEWAY SOUTH": "GS",
}



# Letters for the building, optional space or dash, then a 3-4 digit room number.
ROOM_CODE_PATTERN = re.compile(r"^\s*([A-Za-z]{1,4})\s*-?\s*(\d{3,4})([A-Za-z]?)\s*$")


def expand_building_alias(code):
    """
    Replace a full building name at the beginning of a room
    code with its corresponding abbreviated building code.

    For example, 'Babbio 104' becomes 'BC 104'.
    """
    text = code.strip().upper()

    # Check longer building names first to avoid partial matches.
    for name in sorted(BUILDING_ALIASES, key=len, reverse=True):
        if text.startswith(name + " "):
            return BUILDING_ALIASES[name] + text[len(name):]

    # Return the original code if no building alias is found.
    return code





def parse_room_code(code):
    """
    Split a room code into building, floor, and a normalised code.

    The floor is every digit except the last two: '330' is floor 3 and
    '1104' is floor 11.

    Args:
        code (str): Room code as a person might type it, e.g. 'eas330'.

    Returns:
        tuple[str, int, str]: (building code, floor, normalised code),
        e.g. ('EAS', 3, 'EAS 330').

    Raises:
        TypeError: If code is not a string.
        InvalidRoomCodeError: If code is not in the BUILDING NUMBER form.
    """
    if not isinstance(code, str):
        raise TypeError(f"Room code must be text, got {type(code).__name__}")


    code = expand_building_alias(code)

    match = ROOM_CODE_PATTERN.match(code)
    if match is None:
        raise InvalidRoomCodeError(
            f"'{code}' is not a room code. Use a building and number, like 'EAS 330'.")

    building = match.group(1).upper()
    digits = match.group(2)
    floor = int(digits[:-2])
    number = digits + match.group(3).upper()
    return building, floor, f"{building} {number}"


class Room:
    """A single classroom, identified by its code (e.g. 'EAS 330')."""

    def __init__(self, code, node_id, capacity):
        """
        Create a room.

        Args:
            code (str): Room code; it is normalised, so 'eas330' becomes 'EAS 330'.
            node_id (str): Id of the room's location in the campus graph.
            capacity (int): Number of seats.
        """
        self.building, self.floor, self.code = parse_room_code(code)
        self.node_id = node_id
        self.capacity = int(capacity)

    def __str__(self):
        """Return a short description, e.g. 'EAS 330 (floor 3, 40 seats)'."""
        return f"{self.code} (floor {self.floor}, {self.capacity} seats)"

    def __repr__(self):
        """Return a developer-friendly representation."""
        return f"Room({self.code!r}, {self.node_id!r}, {self.capacity})"

    def __eq__(self, other):
        """Two rooms are equal when they have the same room code."""
        if not isinstance(other, Room):
            return NotImplemented
        return self.code == other.code

    def __hash__(self):
        """Hash by room code so rooms can be stored in sets and dict keys."""
        return hash(self.code)


class Floor:
    """One floor of a building and the rooms on it."""

    def __init__(self, number):
        """
        Create an empty floor.

        Args:
            number (int): Floor number (1 is the ground floor).
        """
        self.number = number
        self.rooms = {}  # room code -> Room

    def add_room(self, room):
        """Add a Room to this floor, refusing rooms that belong to another floor."""
        if room.floor != self.number:
            raise ValueError(f"{room.code} is on floor {room.floor}, not floor {self.number}")
        self.rooms[room.code] = room

    def __len__(self):
        """Return the number of rooms on the floor."""
        return len(self.rooms)

    def __contains__(self, code):
        """Support `'EAS 330' in floor`."""
        return code in self.rooms

    def __str__(self):
        """Return e.g. 'Floor 3: EAS 330, EAS 340'."""
        return f"Floor {self.number}: {', '.join(sorted(self.rooms)) or 'no classrooms'}"


class Building:
    """A campus building made of floors (composition: Building has Floor objects)."""

    def __init__(self, code, name, floor_count, x, y, lowest_floor=1):
        """
        Create a building with empty floors.

        Args:
            code (str): Short code used in room codes, e.g. 'EAS'.
            name (str): Full name, e.g. 'Edwin A. Stevens Hall'.
            floor_count (int): Number of floors.
            x (float): East position of the main entrance, in metres.
            y (float): North position of the main entrance, in metres.
            lowest_floor (int): Lowest floor number, 0 for a basement.
        """
        self.code = code.upper()
        self.name = name
        self.position = (float(x), float(y))  # tuple: coordinates never change
        first = int(lowest_floor)
        self.floors = {number: Floor(number) for number in range(first, first + int(floor_count))}

    def add_room(self, room):
        """Place a Room on the correct floor of this building."""
        if room.floor not in self.floors:
            raise ValueError(f"{self.name} has no floor {room.floor}")
        self.floors[room.floor].add_room(room)

    def find_room(self, code):
        """
        Look up a room in this building.

        Raises:
            UnknownRoomError: If the room is not in the building.
        """
        _, floor, normalised = parse_room_code(code)
        floor_obj = self.floors.get(floor)
        if floor_obj is None or normalised not in floor_obj:
            raise UnknownRoomError(f"{normalised} is not a classroom in {self.name}")
        return floor_obj.rooms[normalised]

    def rooms(self):
        """Yield every Room in the building, floor by floor (generator)."""
        for number in sorted(self.floors):
            yield from self.floors[number].rooms.values()

    def __len__(self):
        """Return the number of classrooms in the building."""
        return sum(len(floor) for floor in self.floors.values())

    def __str__(self):
        """Return e.g. 'EAS - Edwin A. Stevens Hall (3 floors, 5 classrooms)'."""
        return f"{self.code} - {self.name} ({len(self.floors)} floors, {len(self)} classrooms)"


class Campus:
    """All buildings on campus, with lookups by building code and room code."""

    def __init__(self):
        """Create an empty campus; use Campus.from_csv() to load the real data."""
        self.buildings = {}  # building code -> Building

    @classmethod
    def from_csv(cls, buildings_file="buildings.csv", rooms_file="rooms.csv"):
        """
        Build a Campus from the buildings and rooms CSV files.

        Raises:
            DataLoadError: If a file is missing or malformed.
        """
        campus = cls()
        buildings = read_table(buildings_file, ("code", "name", "floors", "x", "y"))
        for row in buildings.itertuples(index=False):
            campus.add_building(Building(row.code, row.name, row.floors, row.x, row.y,
                                         getattr(row, "lowest_floor", 1)))

        rooms = read_table(rooms_file, ("room_code", "node_id", "capacity"))
        for row in rooms.itertuples(index=False):
            room = Room(row.room_code, row.node_id, row.capacity)
            campus.building(room.building).add_room(room)
        return campus

    def add_building(self, building):
        """Add a Building to the campus."""
        self.buildings[building.code] = building

    def building(self, code):
        """
        Return the Building with this code.

        Raises:
            UnknownLocationError: If no building has that code.
        """
        try:
            return self.buildings[code.upper()]
        except KeyError:
            known = ", ".join(sorted(self.buildings))
            raise UnknownLocationError(f"No building '{code}'. Known buildings: {known}") from None

    def find_room(self, code):
        """
        Return the Room for a room code typed by a user.

        Raises:
            InvalidRoomCodeError: If the code is malformed.
            UnknownRoomError: If the building or room does not exist.
        """
        building_code, _, normalised = parse_room_code(code)
        if building_code not in self.buildings:
            raise UnknownRoomError(f"{normalised}: there is no building '{building_code}' in the data")
        return self.buildings[building_code].find_room(normalised)

    def all_room_codes(self):
        """Return the set of every room code on campus (set comprehension)."""
        return {room.code for building in self.buildings.values() for room in building.rooms()}

    def __len__(self):
        """Return the number of classrooms on campus."""
        return sum(len(building) for building in self.buildings.values())

    def __str__(self):
        """Return a multi-line summary listing each building."""
        lines = [f"Campus with {len(self.buildings)} buildings and {len(self)} classrooms"]
        lines += [f"  {building}" for building in self.buildings.values()]
        return "\n".join(lines)


if __name__ == "__main__":
    # Self-check when run directly: load the data and look up a room.
    campus = Campus.from_csv()
    print(campus)
    print(campus.find_room("eas330"))
