from scheduler.models import (
    Allocation,
    Batch,
    Constraint,
    FixedActivity,
    Section,
    Semester,
    Unavailability,
)

from .courses import create_courses
from .resources import create_calendar, create_faculty, create_rooms


def create_allocations():
    # Semester
    sem3, _ = Semester.objects.get_or_create(
        number=3,
        academic_year="2026-27",
        defaults={"name": "Odd Semester 3", "is_active": True},
    )

    # Sections & Batches
    cse_a, _ = Section.objects.get_or_create(semester=sem3, name="A", defaults={"strength": 60})
    cse_b, _ = Section.objects.get_or_create(semester=sem3, name="B", defaults={"strength": 60})
    ece_a, _ = Section.objects.get_or_create(semester=sem3, name="C", defaults={"strength": 50})

    a1, _ = Batch.objects.get_or_create(section=cse_a, name="A1", defaults={"strength": 30})
    a2, _ = Batch.objects.get_or_create(section=cse_a, name="A2", defaults={"strength": 30})
    b1, _ = Batch.objects.get_or_create(section=cse_b, name="B1", defaults={"strength": 30})
    b2, _ = Batch.objects.get_or_create(section=cse_b, name="B2", defaults={"strength": 30})
    e1, _ = Batch.objects.get_or_create(section=ece_a, name="E1", defaults={"strength": 25})
    e2, _ = Batch.objects.get_or_create(section=ece_a, name="E2", defaults={"strength": 25})

    days, periods = create_calendar()
    rooms = create_rooms()
    fac = create_faculty()
    courses = create_courses(sem3)

    # Allocations
    alloc_specs = [
        # CSE-A
        (fac["AT"], courses["CS301"], cse_a, None, ""),
        (fac["AT"], courses["CS301L"], cse_a, a1, ""),
        (fac["GH"], courses["CS301L"], cse_a, a2, ""),
        (fac["GH"], courses["CS302"], cse_a, None, ""),
        (fac["AL"], courses["CS303"], cse_a, None, ""),
        (fac["ED"], courses["CS304"], cse_a, None, "COMB-DM"),
        (fac["AT"], courses["CS3E1"], cse_a, None, ""),
        (fac["AL"], courses["CS3E2"], cse_a, None, ""),
        # CSE-B
        (fac["GH"], courses["CS301"], cse_b, None, ""),
        (fac["AT"], courses["CS301L"], cse_b, b1, ""),
        (fac["AL"], courses["CS301L"], cse_b, b2, ""),
        (fac["AL"], courses["CS302"], cse_b, None, ""),
        (fac["GH"], courses["CS303"], cse_b, None, ""),
        (fac["ED"], courses["CS304"], cse_b, None, "COMB-DM"),
        # ECE-A
        (fac["CS"], courses["EC301"], ece_a, None, ""),
        (fac["CS"], courses["EC301L"], ece_a, e1, ""),
        (fac["NT"], courses["EC301L"], ece_a, e2, ""),
        (fac["NT"], courses["EC302"], ece_a, None, ""),
    ]
    allocs = []
    for f_obj, c_obj, s_obj, b_obj, comb in alloc_specs:
        a_obj, _ = Allocation.objects.get_or_create(
            faculty=f_obj,
            course=c_obj,
            section=s_obj,
            batch=b_obj,
            defaults={"combined_group": comb},
        )
        allocs.append(a_obj)
        f_obj.courses.add(c_obj)

    create_fixed_events(fac, days, periods, rooms, allocs)
    create_constraints(courses["CS301"])


def create_fixed_events(fac, days, periods, rooms, allocs):
    # Sample Unavailability
    Unavailability.objects.get_or_create(
        target_type="FACULTY",
        faculty=fac["AT"],
        day=days[0],
        period=periods[1],
        defaults={"reason": "Departmental Committee Meeting"},
    )

    # Sample FixedActivity
    FixedActivity.objects.get_or_create(
        allocation=allocs[5],  # Combined DM
        day=days[1],
        period=periods[1],
        defaults={"room": rooms["SH-201"], "notes": "Combined Lecture Slot"},
    )


def create_constraints(cs301):
    # Sample Constraints
    constraints_data = [
        (
            "Global Faculty Weekly Load Limit",
            "FACULTY_MAX_WEEKLY_LOAD",
            "GLOBAL",
            None,
            None,
            None,
            "18",
            True,
            10,
            True,
        ),
        (
            "Global Faculty Daily Load Limit",
            "FACULTY_MAX_DAILY_LOAD",
            "GLOBAL",
            None,
            None,
            None,
            "4",
            True,
            10,
            True,
        ),
        (
            "Faculty Max Consecutive Periods",
            "FACULTY_MAX_CONSECUTIVE",
            "GLOBAL",
            None,
            None,
            None,
            "3",
            True,
            10,
            True,
        ),
        (
            "Section Max Consecutive Periods",
            "SECTION_MAX_CONSECUTIVE",
            "GLOBAL",
            None,
            None,
            None,
            "4",
            True,
            10,
            True,
        ),
        ("Max Same Course Per Day", "COURSE_MAX_PER_DAY", "GLOBAL", None, None, None, "2", True, 10, True),
        ("Minimise Section Gaps", "MINIMISE_SECTION_GAPS", "GLOBAL", None, None, None, "", False, 20, True),
        ("Spread Courses Across Week", "SPREAD_COURSES", "GLOBAL", None, None, None, "", False, 15, True),
        ("Balance Daily Load", "BALANCE_DAILY_LOAD", "GLOBAL", None, None, None, "", False, 10, True),
        (
            "Prefer Morning for Data Structures",
            "COURSE_PREFERRED_PERIODS",
            "COURSE",
            None,
            None,
            cs301,
            "MORNING",
            False,
            12,
            True,
        ),
        (
            "Avoid Repeated Last Period",
            "AVOID_REPEATED_LAST_PERIOD",
            "GLOBAL",
            None,
            None,
            None,
            "1",
            False,
            8,
            True,
        ),
    ]
    for name, ctype, ttype, f_obj, s_obj, c_obj, val, is_hard, weight, enabled in constraints_data:
        Constraint.objects.get_or_create(
            name=name,
            constraint_type=ctype,
            defaults={
                "target_type": ttype,
                "faculty": f_obj,
                "section": s_obj,
                "course": c_obj,
                "value": val,
                "is_hard": is_hard,
                "weight": weight,
                "enabled": enabled,
            },
        )
