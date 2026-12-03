"""
data_io.py
Reading the campus CSV files and writing text reports.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

All file access goes through this module, so every other module gets the same
error handling: a missing file or a missing column becomes a DataLoadError
with a clear message instead of a raw pandas traceback.
"""

from pathlib import Path

import pandas as pd

from errors import DataLoadError

# Paths are resolved relative to this file, so the program works no matter
# which folder the notebook or terminal was started from.
PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"


def read_table(path, required_columns):
    """
    Read a CSV file into a DataFrame and check that it has the expected columns.

    Args:
        path (str | Path): CSV file to read. Relative names are looked up in data/.
        required_columns (tuple[str, ...]): Column names the file must contain.

    Returns:
        pandas.DataFrame: The file contents.

    Raises:
        DataLoadError: If the file does not exist, is empty, or lacks a column.
    """
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = DATA_DIR / path

    try:
        table = pd.read_csv(path)
    except FileNotFoundError as exc:
        raise DataLoadError(f"Data file not found: {path.name} (looked in {path.parent.name}/)") from exc
    except pd.errors.EmptyDataError as exc:
        raise DataLoadError(f"Data file is empty: {path.name}") from exc

    # Set difference gives every required column the file is missing.
    missing = set(required_columns) - set(table.columns)
    if missing:
        raise DataLoadError(f"{path.name} is missing column(s): {', '.join(sorted(missing))}")
    return table


def write_report(filename, lines):
    """
    Write lines of text to a report file inside the output/ folder.

    Args:
        filename (str): Name of the report file, e.g. 'route_report.txt'.
        lines (Iterable[str]): Lines to write; a newline is added after each.

    Returns:
        Path: Where the report was saved.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)
    report_path = OUTPUT_DIR / filename
    with open(report_path, "w", encoding="utf-8") as report:
        for line in lines:
            report.write(f"{line}\n")
    return report_path


if __name__ == "__main__":
    # Self-check: load every data file and print its size.
    for name, columns in [("buildings.csv", ("code", "name")),
                          ("locations.csv", ("node_id", "kind")),
                          ("connections.csv", ("from_node", "to_node", "seconds")),
                          ("rooms.csv", ("room_code", "node_id"))]:
        frame = read_table(name, columns)
        print(f"{name:16s} {len(frame):4d} rows")
