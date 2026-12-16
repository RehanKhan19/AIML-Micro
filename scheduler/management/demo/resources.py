from datetime import time

from scheduler.models import Designation, Faculty, Period, Room, WorkingDay


def create_calendar():
    # Working Days
    days_data = [
        (0, "Monday", True),
        (1, "Tuesday", True),
        (2, "Wednesday", True),
        (3, "Thursday", True),
        (4, "Friday", True),
        (5, "Saturday", False),
        (6, "Sunday", False),
    ]
    days = {}
    for order, name, is_working in days_data:
        day_obj, _ = WorkingDay.objects.get_or_create(
            day_order=order,
            defaults={"name": name, "is_working": is_working},
        )
        days[order] = day_obj

    # Periods (including breaks)
    periods_data = [
        (1, "P1", time(9, 0), time(9, 50), False),
        (2, "P2", time(9, 50), time(10, 40), False),
        (3, "Morning Break", time(10, 40), time(11, 0), True),
        (4, "P3", time(11, 0), time(11, 50), False),
        (5, "P4", time(11, 50), time(12, 40), False),
        (6, "Lunch Break", time(12, 40), time(13, 30), True),
        (7, "P5", time(13, 30), time(14, 20), False),
        (8, "P6", time(14, 20), time(15, 10), False),
        (9, "P7", time(15, 10), time(16, 0), False),
    ]
    periods = {}
    for num, label, start, end, is_break in periods_data:
        p_obj, _ = Period.objects.get_or_create(
            period_number=num,
            defaults={"label": label, "start_time": start, "end_time": end, "is_break": is_break},
        )
        periods[num] = p_obj
    return days, periods


def create_rooms():
    # Rooms
    rooms_data = [
        ("LH-101", "Lecture Hall 101", "THEORY", 70, "projector,whiteboard", "Main Block"),
        ("LH-102", "Lecture Hall 102", "THEORY", 70, "projector,whiteboard", "Main Block"),
        ("LH-103", "Lecture Hall 103", "THEORY", 60, "projector", "Main Block"),
        ("SH-201", "Seminar Hall 201", "SEMINAR", 130, "projector,audio", "Main Block"),
        ("CL-301", "Computer Lab 1", "LAB", 35, "computers,projector", "CS Block"),
        ("CL-302", "Computer Lab 2", "LAB", 35, "computers,projector", "CS Block"),
        ("EL-303", "Electronics Lab 1", "LAB", 30, "oscilloscope,kits", "EC Block"),
    ]
    rooms = {}
    for code, name, rtype, cap, eq, bldg in rooms_data:
        r_obj, _ = Room.objects.get_or_create(
            code=code,
            defaults={"name": name, "room_type": rtype, "capacity": cap, "equipment": eq, "building": bldg},
        )
        rooms[code] = r_obj
    return rooms


def create_faculty():
    # Faculty
    faculty_data = [
        ("AT", "Dr. Alan Turing", "turing@college.edu"),
        ("GH", "Prof. Grace Hopper", "hopper@college.edu"),
        ("AL", "Dr. Ada Lovelace", "lovelace@college.edu"),
        ("ED", "Prof. Edsger Dijkstra", "dijkstra@college.edu"),
        ("CS", "Dr. Claude Shannon", "shannon@college.edu"),
        ("NT", "Prof. Nikola Tesla", "tesla@college.edu"),
    ]
    assistant_professor, _ = Designation.objects.get_or_create(
        name="Assistant Professor",
        defaults={"max_weekly_hours": 18},
    )
    fac = {}
    for code, name, email in faculty_data:
        f_obj, _ = Faculty.objects.get_or_create(
            code=code,
            defaults={
                "name": name,
                "email": email,
                "designation": assistant_professor,
            },
        )
        if not f_obj.designation_id:
            f_obj.designation = assistant_professor
            f_obj.save(update_fields=["designation"])
        fac[code] = f_obj
    return fac
