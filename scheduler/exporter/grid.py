from collections import defaultdict

from ..models import Period, Timetable, TimetableEntry, WorkingDay


def _to_roman(num: int) -> str:
    """Convert a positive integer semester number to Roman numerals."""
    val_map = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    res = []
    n = max(1, int(num))
    for v, sym in val_map:
        while n >= v:
            res.append(sym)
            n -= v
    return "".join(res)


def _format_time_range(start_t, end_t) -> str:
    """Format time range like '8.00-9.00 AM' or '11.30-12.30 PM'."""
    s_h = start_t.hour % 12 or 12
    e_h = end_t.hour % 12 or 12
    ampm = "AM" if end_t.hour < 12 else "PM"
    return f"{s_h}.{start_t.minute:02d}-{e_h}.{end_t.minute:02d} {ampm}"


def _entry_signature(entry: TimetableEntry, is_faculty: bool = False):
    """Signature used to detect identical consecutive periods for horizontal cell merging."""
    if is_faculty:
        return (
            entry.allocation.course_id,
            entry.allocation.section_id,
            entry.allocation.batch_id,
            entry.room_id,
            entry.session_type,
        )
    return (
        entry.allocation.course_id,
        entry.allocation.faculty_id,
        entry.allocation.batch_id,
        entry.room_id,
        entry.session_type,
    )


def _format_slot_items(entries_list, is_faculty: bool = False):
    """Return list of (top_line, room_code) tuples, collapsing combined-group duplicates for faculty."""
    if not entries_list:
        return []

    if is_faculty:
        grouped = defaultdict(list)
        order = []
        for e in entries_list:
            key = (e.allocation.course_id, e.room_id, e.session_type, e.allocation.batch_id)
            if key not in grouped:
                order.append(key)
            grouped[key].append(e)

        items = []
        for key in order:
            grp = grouped[key]
            rep = grp[0]
            sec_names = ", ".join(
                sorted({f"Sem-{x.allocation.section.semester.number} {x.allocation.section.name}" for x in grp})
            )
            batch_str = f" [{rep.allocation.batch.name}]" if rep.allocation.batch_id else ""
            top_line = f"{rep.allocation.course.code} ({sec_names}{batch_str})"
            items.append((top_line, rep.room.code))
        return items

    items = []
    for e in entries_list:
        course_code = e.allocation.course.code
        fac_code = e.allocation.faculty.code
        if e.allocation.batch_id:
            top_line = f"{course_code} ({fac_code}) [{e.allocation.batch.name}]"
        else:
            top_line = f"{course_code} ({fac_code})"
        items.append((top_line, e.room.code))
    return items


def _collect_grids(timetable: Timetable):
    """Fetch working days, periods, sections, faculty, and per-section / per-faculty entry grids."""
    working_days = list(WorkingDay.objects.filter(is_working=True).order_by("day_order"))
    all_periods = list(Period.objects.order_by("period_number"))
    sections = list(timetable.sections.select_related("semester", "theory_room").all())

    entries = list(
        TimetableEntry.objects.filter(timetable=timetable)
        .select_related(
            "allocation__course",
            "allocation__faculty",
            "allocation__section__semester",
            "allocation__batch",
            "room",
            "day",
            "period",
        )
        .order_by(
            "day__day_order", "period__period_number", "allocation__section__name", "allocation__batch__name"
        )
    )

    sec_grids = defaultdict(lambda: defaultdict(list))
    fac_grids = defaultdict(lambda: defaultdict(list))
    fac_map = {}

    for e in entries:
        sec_grids[e.allocation.section_id][(e.day_id, e.period_id)].append(e)
        fac = e.allocation.faculty
        fac_map[fac.id] = fac
        fac_grids[fac.id][(e.day_id, e.period_id)].append(e)

    faculties = sorted(fac_map.values(), key=lambda f: (f.name, f.code))
    return working_days, all_periods, sections, faculties, sec_grids, fac_grids
