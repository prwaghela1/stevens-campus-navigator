# Stevens Campus Navigator

AAI/CPE/EE 551 course project, Fall 2026, Stevens Institute of Technology.

## Project description

### Overview

New students, visitors, and transfer students often can't find the right building, door, or floor, and the
10 minutes between classes leaves no room for wrong turns. Campus maps show buildings, but they don't give
routes inside buildings, and they can't tell a student whether two back-to-back classes are physically
reachable in time.

The Stevens Campus Navigator models the campus as a weighted graph of entrances, hallways, stairwells,
elevators, classrooms, and outdoor walkways. It finds the fastest walking route to any classroom and uses
the same graph to answer the questions students and staff ask every day.

### Functionalities

| Feature                         | What it does                                                                                                                                                                                                         |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Route finder                    | From a building (`BC`) or room (`GN 204`) to any room (`EAS 330`): fastest route, turn-by-turn directions, walking time, distance, and floors climbed. When a building has several doors, the fastest one is chosen. |
| Elevator-only mode              | Removes stairs from the search, for students with mobility needs or carrying equipment.                                                                                                                              |
| Route map                       | Draws the route on a campus map, marking the start, the end, and every floor change.                                                                                                                                 |
| "Can I make it?" schedule check | Loads a weekly schedule and flags each class change as OK, Tight (less than 3 minutes spare), or Can't make it.                                                                                                      |
| Free rooms near me              | Lists classrooms with no class at a given day and time, nearest first, with the time the next class starts.                                                                                                          |
| Room-check planner              | For staff who check a list of classrooms: orders the rooms to minimise walking and reports the time saved over the listed order.                                                                                     |
| Closures                        | Any connection can be closed (construction, a locked door). Routes are recomputed around it, or the program explains that no route exists.                                                                           |
| Reports                         | Saves a route and a schedule check as text files in `output/`.                                                                                                                                                       |
| Dashboard                       | An interactive notebook dashboard (ipywidgets) with Navigate, My week, Free rooms, and Room check tabs.                                                                                                              |

## Project file and module structure

```
stevens-campus-navigator/
├── main.ipynb            Main program: imports the modules and runs every feature, then opens the dashboard
├── errors.py             Custom exceptions (DataLoadError, InvalidRoomCodeError, UnknownRoomError, NoRouteError, ...)
├── data_io.py            Reads the CSV files (with column checks) and writes text reports
├── campus.py             Room, Floor, Building, Campus classes (composition) and parse_room_code()
├── graph.py              CampusGraph: locations, weighted connections, closures, breadth-first reachability
├── routing.py            Route class (__str__, __add__, __len__, __eq__) and the A* shortest_route() search
├── schedule.py           Schedule loading, check_schedule(), free_rooms()
├── planner.py            plan_room_check(): nearest-neighbour room-check order
├── visualize.py          Matplotlib campus map, route map, and schedule-check chart
├── dashboard.py          ipywidgets dashboard
├── make_sample_bookings.py   Generates data/room_bookings.csv (fixed random seed)
├── data/
│   ├── buildings.csv     5 buildings: code, name, floors, lowest floor, position
│   ├── locations.csv     113 locations: entrances, hallways, stairs, elevators, classrooms
│   ├── connections.csv   134 connections with walking time (seconds), mode, and stairs-free flag
│   ├── rooms.csv         39 real classrooms with seat counts
│   ├── sample_schedule.csv   A sample student's weekly classes
│   ├── room_bookings.csv     Sample classes held in the rooms during the week
│   └── collection/Walking_times_.xlsx   Earlier outdoor estimates (replaced; kept for the record)
├── docs/
│   ├── building_layouts.md   Entrances, stairs, elevators, and indoor times for each building
│   └── data_collection.md    How the outdoor walking times were estimated
├── tests/
│   ├── conftest.py               Shared fixtures (loads the data once)
│   ├── test_campus.py            Room codes, classes, data loading errors
│   ├── test_routing.py           Shortest paths, elevator-only mode, closures, Route operators
│   ├── test_schedule_planner.py  Schedule check, free rooms, room-check planner
│   ├── test_room_codes.py        Letter-suffix and basement room codes
│   └── test_building_aliases.py  Full building names such as "Babbio 104"
├── environment.yml       Conda environment (Python 3.14)
├── requirements.txt      Same packages for pip
├── pytest.ini            Lets the tests import the modules from the project folder
└── README.md
```

`output/` is created when the notebook runs and holds the saved reports.

## Dependencies and environment

| Item                | Version                                                                               |
| ------------------- | ------------------------------------------------------------------------------------- |
| Python              | 3.14 (tested on 3.14.6; 3.12 and 3.13 also work)                                      |
| pandas              | 2.2 or newer: loads and filters every CSV, builds result tables                       |
| NumPy               | 2.0 or newer: 3D positions, straight-line distance estimates for A\*, route distances |
| matplotlib          | 3.9 or newer: campus map, route map, schedule chart                                   |
| ipywidgets          | 8.1 or newer: the interactive dashboard                                               |
| notebook, ipykernel | Jupyter Notebook 7 and the kernel                                                     |
| pytest              | 8 or newer: the test suite                                                            |

Built-in modules used: `heapq`, `collections` (`deque`), `datetime`, `re`, `pathlib`, `typing`, `math`.

**Jupyter kernel:** the notebook runs on a Python 3.14 kernel from the `campus-nav` conda environment,
registered in step 4 below as **"Python 3.14 (campus-nav)"**.

## How to install and run (Windows or Mac)

### Windows Installation Verification

**Test date:** December 15, 2026  
**Operating system:** Windows  
**Environment:** Anaconda (`campus-nav`)  
**Python version:** 3.14.11  
**pytest version:** 9.2.0

The project was successfully installed on Windows using the Conda environment specified in `environment.yml`.

**Environment setup:**

```bash
conda env create -f environment.yml
conda activate campus-nav
```

**Automated testing:**

```bash
python -m pytest -v
```

**Result:** All 45 tests passed successfully with no failures.

**Jupyter Notebook verification:**

```bash
jupyter notebook main.ipynb
```

The notebook was launched using the `Python 3.14 (campus-nav)` kernel.

**Notebook execution result:** All notebook cells executed successfully without unexpected errors.

These steps use Anaconda. If you prefer plain Python, see the pip option at the end of this section.

### 1. Install Anaconda (skip if already installed)

Download and install Anaconda from https://www.anaconda.com/download and accept the defaults.

### 2. Open a terminal

- **Windows:** Start menu → **Anaconda Prompt**.
- **Mac:** Applications → Utilities → **Terminal**.

### 3. Download the project

If Git is installed:

```bash
git clone https://github.com/prwaghela1/stevens-campus-navigator.git
cd stevens-campus-navigator
```

Without Git: on the GitHub page click **Code → Download ZIP**, unzip it, and `cd` into the unzipped
`stevens-campus-navigator` folder in the terminal.

### 4. Create the environment and register the Jupyter kernel

Run these one at a time, from inside the project folder (the same on Windows and Mac):

```bash
conda env create -f environment.yml
conda activate campus-nav
python -m ipykernel install --user --name campus-nav --display-name "Python 3.14 (campus-nav)"
```

`conda env create` takes a few minutes the first time. Check it worked:

```bash
python --version
```

It should print `Python 3.14.x`.

### 5. Run the tests

```bash
python -m pytest -v
```

Expected result: **45 passed**.

### 6. Run the main program

```bash
jupyter notebook main.ipynb
```

The notebook opens in your browser. Then:

1. Menu **Kernel → Change Kernel…** → choose **Python 3.14 (campus-nav)**.
2. Menu **Kernel → Restart Kernel and Run All Cells…** → confirm **Restart**.
3. Scroll through the results. Every cell runs without errors, and you should see:
   - Section 1: the campus summary (5 buildings, 39 classrooms, 113 locations, 134 connections).
   - Section 2: directions from Babbio Center to EAS 330 (2 min 49 s, through the EAS River St entrance) and a map.
   - Section 3: the fastest and elevator-only times from BU 714 to GN 213 (3 min 46 s and 4 min 4 s).
   - Section 5: error messages for bad room codes, a blocked route, and a missing file. These are expected
     and show the error handling working.
   - Section 6: the schedule check table and chart (3 OK, 1 Tight: only 1 minute spare from BC 304 to GN 204).
   - Section 8: the room-check order, saving 5 min 24 s over the listed order.
   - Section 9: two reports saved to `output/`.
   - Section 10: the dashboard. Press the blue button on each tab to try it with your own inputs.

**Using VS Code instead:** open the project folder, open `main.ipynb`, click **Select Kernel** (top right)
→ **Jupyter Kernel…** → **Python 3.14 (campus-nav)**, then click **Run All**.

### Optional: run a single module

Each module also runs on its own and prints a quick self-check, for example:

```bash
python routing.py
```

### Pip option (no Anaconda)

Install Python 3.14 from https://www.python.org/downloads/, then from the project folder:

```bash
# Windows
py -3.14 -m venv .venv
.venv\Scripts\activate

# Mac
python3.14 -m venv .venv
source .venv/bin/activate

# Both
pip install -r requirements.txt
python -m ipykernel install --user --name campus-nav --display-name "Python 3.14 (campus-nav)"
```

Then continue from step 5.

## Data Sources

All data is in `data/` and was put together by the group for this project. No outside dataset is used.

- **Classrooms and seat counts** (`rooms.csv`): the 39 classrooms in Babbio Center, Burchard, Edwin A.
  Stevens Hall, and Gateway North and South, from the Stevens Classroom Management classroom list.
- **Building layouts and indoor walking times** (`locations.csv`, `connections.csv`): entrances,
  staircases, elevators, elevator waits, and walking times inside each building, provided by Pratham
  Waghela from first-hand knowledge of these buildings. Details and assumptions are in
  [`docs/building_layouts.md`](docs/building_layouts.md).
- **Building positions** (`buildings.csv`): metres east and north of Babbio Center, measured on the
  official Stevens campus map (scale taken from the DeBaun Athletic Complex field, about 105 m long).
- **Outdoor walking times between buildings** (`connections.csv`, mode `outdoor`): the distance between
  buildings on the official campus map, plus 20% for paths and corners, at 1.3 m/s, plus time to cross
  River St or 6th St, rounded to 5 s and checked by Pratham Waghela against walking them. The distances
  and times are listed in [`docs/building_layouts.md`](docs/building_layouts.md). These are estimates
  from the map, not stopwatch measurements.
- **Earlier estimates:** a first set of outdoor times prepared by Joseph Sayers with AI assistance
  (`data/collection/Walking_times_.xlsx`, [`docs/data_collection.md`](docs/data_collection.md)) assumed
  the buildings were much farther apart than they are on the map, so it was replaced and is no longer
  used by the program.
- **Student schedule** (`sample_schedule.csv`): a sample weekly schedule written by Sanat Kandalkar
  using the real room codes.
- **Room bookings** (`room_bookings.csv`): sample classes generated by `make_sample_bookings.py` with a
  fixed random seed, so the free-room finder has a full week to work with. This is not the real Stevens
  timetable.

## How the requirements are met

### Part 1

| #   | Requirement                        | Where                                                                                                                                                                                                                                                                                                                                                              |
| --- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | Two related classes                | `campus.py`: `Campus` has `Building` objects, `Building` has `Floor` objects, `Floor` has `Room` objects (composition). `routing.Route` and `graph.CampusGraph` are also full classes with logic.                                                                                                                                                                  |
| 2   | Two functions                      | `routing.shortest_route()` (A\* search), `schedule.check_schedule()`, `schedule.free_rooms()`, `planner.plan_room_check()`, `campus.parse_room_code()`                                                                                                                                                                                                             |
| 3   | Two advanced libraries             | pandas (`data_io.read_table`, schedule and free-room tables), NumPy (`graph.position`, `graph.estimate_seconds` for the A\* estimate, `Route.distance_m`), matplotlib (`visualize.py`)                                                                                                                                                                             |
| 4   | Exceptions and Pytest              | Custom errors in `errors.py`. Handled cases: invalid room code (`InvalidRoomCodeError`), unknown room (`UnknownRoomError`), missing or malformed file (`DataLoadError`), unreachable destination (`NoRouteError`), wrong input type (`TypeError`), bad times in a schedule file. See notebook section 5 and `dashboard.make_handler`. 45 Pytest tests in `tests/`. |
| 5   | Data I/O                           | Reads six CSV files (`data_io.read_table`, `Campus.from_csv`, `CampusGraph.from_csv`, `schedule.load_meetings`); writes reports (`data_io.write_report`, notebook section 9) and the bookings CSV (`make_sample_bookings.py`).                                                                                                                                     |
| 6   | Loops and if statements            | `for` loops when loading data and checking schedules; `while` loops in `shortest_route`, `reachable_from`, `plan_room_check`, `Route.directions`; `if` statements for validation, accessibility filtering, and status decisions.                                                                                                                                   |
| 7   | Mutable and immutable types        | Mutable: dict (`CampusGraph.adjacency`), list (`Route.path`), set (`CampusGraph.closed`, visited sets). Immutable: tuple (`Building.position`, `Location` and `Meeting` NamedTuples), str (room codes), int/float (times, floors).                                                                                                                                 |
| 8   | `__str__` and operator overloading | `__str__` on `Room`, `Floor`, `Building`, `Campus`, `CampusGraph`, `Route`. `Route.__add__` joins routes (notebook section 4); also `__len__`, `__eq__`, `__contains__`.                                                                                                                                                                                           |
| 9   | Docstrings, headers, comments      | Every module starts with a header docstring; every class and function has a docstring directly under its definition; comments explain design decisions.                                                                                                                                                                                                            |
| 10  | `__name__`                         | Every module has an `if __name__ == "__main__":` self-check that runs only when the file is run directly, not when it is imported by the notebook.                                                                                                                                                                                                                 |

### Part 2 (9 components)

| Component             | Where                                                                                                                                                        |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Comprehension         | Set comprehension in `Campus.all_room_codes`, dict comprehension in `Building.__init__` and `plan_room_check`, list comprehension in `CampusGraph.entrances` |
| Built-in modules      | `heapq` (priority queue for A\*), `collections.deque`, `datetime`, `re` (room-code pattern)                                                                  |
| Generator             | `Route.directions()` yields one instruction at a time; `CampusGraph.neighbors()` and `Building.rooms()` are generators                                       |
| Special functions     | `zip` (pairing consecutive classes and route legs), `lambda` (sort key in `check_schedule`)                                                                  |
| Set operations        | Set difference for free rooms (`all rooms - occupied`) and for missing CSV columns                                                                           |
| Recursion             | `routing.rebuild_path()` rebuilds the route from the search's predecessor map                                                                                |
| Closure               | `dashboard.make_handler()` returns a button handler that remembers its output area and action                                                                |
| Linear data structure | Queue (`deque`) in `CampusGraph.reachable_from` (breadth-first search) and `planner.build_tour`                                                              |
| getattr               | `Campus.from_csv` uses `getattr(row, "lowest_floor", 1)` to read an optional column, defaulting to floor 1                                                   |

### Grading rubric

| Rubric item          | How it is addressed                                                                                                                                                                          |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Program correctness  | `test_astar_matches_full_dijkstra` checks every room-to-room route against an exhaustive search; edge cases (closures, bad input, missing files) are tested and shown in notebook section 5. |
| Code structure       | `main.ipynb` only calls functions; all logic is in 10 modules with one job each.                                                                                                             |
| Names and formatting | PEP 8 names (`snake_case` functions, `CapWords` classes, `UPPER_CASE` constants).                                                                                                            |
| Documentation        | Module headers, docstrings, and comments throughout; this README.                                                                                                                            |
| Logical flow         | Data loading → graph → routing → features → visualisation → dashboard, each building on the last.                                                                                            |

## Group members

| Name            | Email                | Stevens ID |
| --------------- | -------------------- | ---------- |
| Pratham Waghela | pwaghela@stevens.edu | 20039631   |
| Sanat Kandalkar | skandalk@stevens.edu | 20041780   |
| Joseph Sayers   | jsayers@stevens.edu  | 20019983   |

## Contributions

| Member          | Main contributions                                                                                                                                                                                                                                         |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pratham Waghela | Project design and core code (campus classes, graph and A\* routing, schedule check, free rooms, room-check planner, maps, dashboard and its improvements); real classroom list and building layouts; campus data files; main notebook; core tests; README |
| Sanat Kandalkar | Room codes with a letter suffix (EAS 229A); basement level 0 support (Gateway South); telling outdoor points apart from basement floors in routing and maps; room-code tests; sample student schedule                                                      |
| Joseph Sayers   | Outdoor walking-time estimates and their documentation; accepting full building names (Babbio 104); building-name tests; README data section                                                                                                               |

## Project Demonstration Video

The following video demonstrates the functionality of the
Stevens Campus Navigator, including its user interface,
navigation features, and campus routing capabilities.

[Watch the Stevens Campus Navigator Demo on YouTube](https://www.youtube.com/watch?v=1cOC-H87IbA)
