"""
make_sample_bookings.py
Generate the sample room bookings used by the free-room finder.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

The real Stevens timetable is not public data we can redistribute, so the
free-room finder runs on sample bookings. This script makes them
reproducible: every real classroom gets classes in standard 75-minute slots,
chosen with a fixed random seed, and every class in the sample student
schedule is included so the two files agree. Run it from the project folder:

    python make_sample_bookings.py
"""

import csv
import random

from data_io import DATA_DIR, read_table

SEED = 551              # fixed seed, so the same file is produced every time
BOOKING_CHANCE = 0.45   # share of slots that hold a class
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri")
SLOTS = (("08:00", "09:15"), ("09:30", "10:45"), ("11:00", "12:15"), ("12:30", "13:45"),
         ("14:00", "15:15"), ("15:30", "16:45"), ("17:00", "18:15"), ("18:30", "19:45"))
COURSES = ("CS 115", "CS 284", "MA 121", "MA 221", "PEP 111", "CH 115", "E 121", "ME 225",
           "EE 250", "BT 181", "HUM 103", "SSW 215", "CPE 360", "ME 342", "FE 610")


def overlaps(start, end, other_start, other_end):
    """Return True if two HH:MM time ranges overlap (string comparison works for HH:MM)."""
    return start < other_end and other_start < end


def make_bookings(room_codes, student_classes, seed=SEED):
    """
    Build a week of bookings for the given rooms.

    Args:
        room_codes (list[str]): Every classroom to fill.
        student_classes (list[list[str]]): Rows of course, day, start, end, room_code
            that must appear in the bookings.
        seed (int): Random seed, so the output is reproducible.

    Returns:
        list[list[str]]: Booking rows sorted by day, start time, and room.
    """
    rng = random.Random(seed)
    bookings = [list(row) for row in student_classes]
    for room in room_codes:
        for day in DAYS:
            for start, end in SLOTS:
                # Skip any slot that clashes with a student class in the same room.
                clash = any(row[4] == room and row[1] == day and overlaps(start, end, row[2], row[3])
                            for row in student_classes)
                if not clash and rng.random() < BOOKING_CHANCE:
                    bookings.append([rng.choice(COURSES), day, start, end, room])
    return sorted(bookings, key=lambda row: (DAYS.index(row[1]), row[2], row[4]))


def write_bookings(rows, filename="room_bookings.csv"):
    """Write booking rows to data/ with a header line, and return the path."""
    path = DATA_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(["course", "day", "start", "end", "room_code"])
        writer.writerows(rows)
    return path


if __name__ == "__main__":
    rooms = read_table("rooms.csv", ("room_code",))["room_code"].tolist()
    schedule = read_table("sample_schedule.csv", ("course", "day", "start", "end", "room_code"))
    rows = make_bookings(rooms, schedule.astype(str).values.tolist())
    print(f"Wrote {len(rows)} bookings to {write_bookings(rows)}")
