"""
dashboard.py
Interactive notebook dashboard (ipywidgets) for the Stevens Campus Navigator.

Project : Stevens Campus Navigator
Course  : AAI/CPE/EE 551, Fall 2026, Stevens Institute of Technology
Team    : Pratham Waghela, Sanat Kandalkar, Joseph Sayers

Four tabs: Navigate, My week, Free rooms, and Room check. Every button runs
through make_handler(), a closure that clears the tab's output area and turns
navigator errors into a friendly message instead of a traceback.
"""

import matplotlib.pyplot as plt

from errors import NavigatorError
from planner import plan_room_check
from routing import format_duration, route_between
from schedule import DAYS, check_schedule, free_rooms
from visualize import plot_route, plot_schedule_check


def make_handler(output, action):
    """
    Wrap a dashboard action so it prints into one Output widget (closure).

    The inner function remembers `output` and `action` from this call, so each
    button gets its own handler without any global state.
    """
    def handler(_button):
        """Run the action inside the output area, showing errors as messages."""
        output.clear_output()
        with output:
            try:
                action()
            except (NavigatorError, ValueError, TypeError) as exc:
                print(f"Sorry, that didn't work: {exc}")
    return handler


def place_labels(campus):
    """
    Map what the dropdowns show to what the navigator understands.

    Buildings are listed by full name with their code, e.g. 'Babbio Center (BC)';
    rooms are listed by code, e.g. 'BC 104'.
    """
    labels = {f"{building.name} ({code})": code for code, building in sorted(campus.buildings.items())}
    labels.update({code: code for code in sorted(campus.all_room_codes())})
    return labels


def build_dashboard(campus, graph, schedule, bookings):
    """
    Build the four-tab dashboard.

    Args:
        campus (Campus): Buildings and rooms.
        graph (CampusGraph): Walkable campus graph.
        schedule (list[Meeting]): The student's weekly classes.
        bookings (list[Meeting]): Every class held in the rooms.

    Returns:
        ipywidgets.Tab: Display it in a notebook cell.
    """
    import ipywidgets as widgets  # imported here so the other modules work without it

    labels = place_labels(campus)
    places = list(labels)
    wide = widgets.Layout(width="360px")

    def chosen(box):
        """Turn a dropdown's text into a place the navigator understands; typed text passes through."""
        return labels.get(box.value.strip(), box.value)

    def label_of(code):
        """Return the dropdown text for a building or room code."""
        return next((label for label, place in labels.items() if place == code), code)

    # Navigate: route between any two buildings or rooms.
    origin = widgets.Combobox(options=places, value=label_of("BC"), description="From", layout=wide)
    destination = widgets.Combobox(options=places, value="EAS 330", description="To", layout=wide)
    nav_elevator = widgets.Checkbox(description="Elevator only (no stairs)")
    nav_button = widgets.Button(description="Find route", button_style="primary")
    swap_button = widgets.Button(description="Swap", icon="exchange", tooltip="Reverse the route")
    nav_summary = widgets.HTML()  # one-line summary shown above the directions
    nav_output = widgets.Output()

    def show_route():
        """Find and draw the route between the two chosen places."""
        nav_summary.value = ""  # cleared first, so an error never leaves an old summary showing
        route = route_between(campus, graph, chosen(origin), chosen(destination), nav_elevator.value)
        mode = "elevator only" if nav_elevator.value else "stairs allowed"
        nav_summary.value = (f"<b style='font-size:15px'>{format_duration(route.total_seconds)}</b>"
                             f" &middot; about {route.distance_m:.0f} m"
                             f" &middot; {route.floors_climbed} floor(s) up &middot; {mode}")
        print(route)
        plot_route(route, campus, graph)
        plt.show()

    def swap_places(_button):
        """Swap the From and To boxes so the route runs the other way."""
        origin.value, destination.value = destination.value, origin.value

    nav_button.on_click(make_handler(nav_output, show_route))
    swap_button.on_click(swap_places)
    navigate = widgets.VBox([widgets.HBox([origin, destination]),
                             widgets.HBox([nav_elevator, swap_button, nav_button]),
                             nav_summary, nav_output])

    # My week: check every class transition in the loaded schedule.
    week_elevator = widgets.Checkbox(description="Elevator only (no stairs)")
    week_button = widgets.Button(description="Check my week", button_style="primary")
    week_output = widgets.Output()

    def show_week():
        """Check every class change in the loaded schedule."""
        check = check_schedule(schedule, campus, graph, week_elevator.value)
        print(check.to_string(index=False))
        plot_schedule_check(check)
        plt.show()

    week_button.on_click(make_handler(week_output, show_week))
    my_week = widgets.VBox([widgets.HBox([week_elevator, week_button]), week_output])

    # Free rooms: empty classrooms nearest to the student right now.
    day = widgets.Dropdown(options=DAYS, value="Mon", description="Day")
    at = widgets.Text(value="10:00", description="Time", placeholder="14:30", layout=wide)
    near = widgets.Combobox(options=places, value=label_of("GN"), description="I'm at", layout=wide)
    free_button = widgets.Button(description="Find free rooms", button_style="primary")
    free_output = widgets.Output()

    def show_free_rooms():
        """List free classrooms nearest to the chosen place."""
        table = free_rooms(bookings, campus, graph, day.value, at.value, chosen(near))
        if table.empty:
            print("No free classrooms at that time.")
        else:
            print(table.to_string(index=False))

    free_button.on_click(make_handler(free_output, show_free_rooms))
    free = widgets.VBox([widgets.HBox([day, at, near]), free_button, free_output])

    # Room check: best order to visit a list of rooms.
    check_start = widgets.Combobox(options=places, value=label_of("BC"), description="Start", layout=wide)
    # Pre-select rooms in different buildings, skipping any that are not in the data.
    sample_round = [code for code in ("GN 204", "BC 210", "EAS 222", "BU 430")
                    if code in campus.all_room_codes()]
    rooms_to_check = widgets.SelectMultiple(options=sorted(campus.all_room_codes()),
                                            value=sample_round,
                                            description="Rooms", rows=8)
    check_button = widgets.Button(description="Plan round", button_style="primary")
    check_output = widgets.Output()

    def show_plan():
        """Plan and draw the room-check round."""
        plan = plan_room_check(campus, graph, chosen(check_start), list(rooms_to_check.value))
        print("Visit in this order:", " → ".join(plan.order))
        print(f"Total walking: {format_duration(plan.route.total_seconds)} "
              f"(saves {format_duration(plan.saved_seconds)} over the listed order)\n")
        print(plan.route)
        plot_route(plan.route, campus, graph, title="Room-check round")
        plt.show()

    check_button.on_click(make_handler(check_output, show_plan))
    room_check = widgets.VBox([check_start, rooms_to_check, check_button, check_output])

    tabs = widgets.Tab(children=[navigate, my_week, free, room_check])
    for index, title in enumerate(["Navigate", "My week", "Free rooms", "Room check"]):
        tabs.set_title(index, title)
    return tabs


if __name__ == "__main__":
    # The dashboard needs a notebook; from a terminal, just confirm it builds.
    from campus import Campus
    from graph import CampusGraph
    from schedule import load_meetings

    dashboard = build_dashboard(Campus.from_csv(), CampusGraph.from_csv(),
                                load_meetings("sample_schedule.csv"),
                                load_meetings("room_bookings.csv"))
    print(f"Dashboard built with {len(dashboard.children)} tabs. Open main.ipynb to use it.")
