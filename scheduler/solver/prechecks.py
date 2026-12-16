from collections import defaultdict
from typing import Dict, List

from ..models import (
    Allocation,
    Constraint,
    FixedActivity,
    Period,
    Room,
    Section,
    WorkingDay,
)
from .sessions import _get_matching_rooms, build_session_units


def run_prechecks(sections: List[Section]) -> List[str]:
    """Validate data feasibility before invoking CP-SAT. Returns list of human-readable error strings."""
    errors: List[str] = []
    if not sections:
        errors.append("No sections selected for timetable generation.")
        return errors

    working_days = list(WorkingDay.objects.filter(is_working=True).order_by("day_order"))
    if not working_days:
        errors.append("No working days are configured. Enable at least one WorkingDay.")
        return errors

    all_periods = list(Period.objects.order_by("period_number"))
    teaching_periods = [p for p in all_periods if not p.is_break]
    if not teaching_periods:
        errors.append("No teaching periods are configured.")
        return errors

    allowed_nums_by_day = {d.id: d.get_allowed_period_numbers(teaching_periods) for d in working_days}
    total_weekly_slots = sum(len(nums) for nums in allowed_nums_by_day.values())

    units = build_session_units(sections)
    if not units:
        errors.append("No course allocations found for the selected sections.")
        return errors

    batch_allocations = Allocation.objects.filter(section__in=sections, batch__isnull=False).select_related(
        "course", "section"
    )
    checked_course_sections = set()
    for alloc in batch_allocations:
        course_section = (alloc.course_id, alloc.section_id)
        if course_section in checked_course_sections:
            continue
        checked_course_sections.add(course_section)
        if not alloc.course.lab_hours:
            errors.append(
                f"Course {alloc.course.code} has a batch allocation for {alloc.section}, but batches "
                "can only be allocated for labs."
            )
            continue
        if (alloc.course.theory_hours or alloc.course.tutorial_hours) and not Allocation.objects.filter(
            section=alloc.section, course=alloc.course, batch__isnull=True
        ).exists():
            errors.append(
                f"Course {alloc.course.code} has batch lab allocations for {alloc.section} but no "
                "whole-section allocation for its theory/tutorial classes."
            )

    rooms = list(Room.objects.all())
    if not rooms:
        errors.append("No rooms are configured.")
        return errors

    # 1. Check room availability for every session unit
    for unit in units:
        matching_rooms = _get_matching_rooms(unit, rooms)
        if not matching_rooms:
            eq_str = ", ".join(sorted(unit.required_equipment)) or "none"
            assigned = {
                a.section.theory_room.code for a in unit.allocations if a.section.theory_room_id is not None
            }
            if unit.session_type != "LAB" and unit.required_room_type == "THEORY" and len(assigned) == 1:
                errors.append(
                    f"Assigned theory classroom {next(iter(assigned))} is not suitable for {unit.course.code} "
                    f"(need capacity >= {unit.required_capacity}, equipment: {eq_str})."
                )
            else:
                errors.append(
                    f"No suitable {unit.required_room_type} room found for {unit.course.code} "
                    f"(need capacity >= {unit.required_capacity}, equipment: {eq_str})."
                )

    # 2. Check consecutive non-break slots for lab blocks
    for unit in units:
        if unit.duration > 1:
            valid_starts = 0
            for idx in range(len(all_periods) - unit.duration + 1):
                block = all_periods[idx : idx + unit.duration]
                if all(not p.is_break for p in block):
                    valid_starts += 1
            if valid_starts == 0:
                errors.append(
                    f"Lab course {unit.course.code} requires {unit.duration} consecutive non-break periods, "
                    f"but no valid consecutive block exists in the daily period schedule."
                )

    # 3. Check section weekly hours vs available slots (accounting for elective groups once)
    for sec in sections:
        sec_units = [u for u in units if sec.id in u.section_ids]
        whole_non_elec = sum(u.duration for u in sec_units if u.batch_id is None and not u.elective_group)
        elec_hours_by_group: Dict[str, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
        for u in sec_units:
            if u.batch_id is None and u.elective_group:
                elec_hours_by_group[u.elective_group][u.course.id] += u.duration
        elec_total = 0
        for eg, course_hrs in elec_hours_by_group.items():
            hrs_set = set(course_hrs.values())
            if len(hrs_set) > 1:
                errors.append(
                    f"Section {sec} has elective group '{eg}' with mismatched weekly hours across courses."
                )
            elec_total += max(hrs_set) if hrs_set else 0

        batch_hours: Dict[int, int] = defaultdict(int)
        for u in sec_units:
            if u.batch_id is not None:
                batch_hours[u.batch_id] += u.duration
        max_batch_hrs = max(batch_hours.values()) if batch_hours else 0

        required_slots = whole_non_elec + elec_total + max_batch_hrs
        if required_slots > total_weekly_slots:
            errors.append(
                f"Section {sec} requires {required_slots} weekly slots, but only {total_weekly_slots} teaching slots exist."
            )

    # 4. Check faculty weekly load vs hard FACULTY_MAX_WEEKLY_LOAD constraints
    faculty_hours: Dict[int, int] = defaultdict(int)
    faculty_objs = {}
    for u in units:
        faculty_hours[u.faculty_id] += u.duration
        faculty_objs[u.faculty_id] = u.allocations[0].faculty

    for fid, hrs in faculty_hours.items():
        faculty = faculty_objs[fid]
        if hrs > total_weekly_slots:
            errors.append(
                f"Faculty {faculty} has {hrs} allocated hours, exceeding total weekly teaching slots ({total_weekly_slots})."
            )
        if not faculty.designation_id:
            errors.append(f"Faculty {faculty} has no designation with a configured weekly maximum.")
            continue
        weekly_max = faculty.weekly_max_hours
        if weekly_max is None:
            errors.append(f"Faculty {faculty} has a special designation but no weekly maximum configured.")
            continue
        if hrs > weekly_max:
            max_source = (
                "special designation"
                if faculty.has_special_designation
                else f"designation {faculty.designation.name}"
            )
            errors.append(
                f"Faculty {faculty} has {hrs} allocated hours, exceeding the {max_source} weekly maximum of {weekly_max}."
            )

    hard_weekly_limits = Constraint.objects.filter(
        enabled=True, is_hard=True, constraint_type="FACULTY_MAX_WEEKLY_LOAD"
    )
    for c in hard_weekly_limits:
        limit = int(c.value.strip())
        if c.target_type == "FACULTY" and c.faculty_id in faculty_hours:
            hrs = faculty_hours[c.faculty_id]
            if hrs > limit:
                errors.append(f"Faculty {c.faculty} has {hrs} hours but the limit is {limit}.")
        elif c.target_type == "GLOBAL":
            for fid, hrs in faculty_hours.items():
                if hrs > limit:
                    errors.append(f"Faculty {faculty_objs[fid]} has {hrs} hours but the global limit is {limit}.")

    # 5. Check FixedActivities validity
    section_id_set = {s.id for s in sections}
    for fa in FixedActivity.objects.select_related("allocation", "day", "period", "room"):
        if fa.allocation.section_id in section_id_set:
            if not fa.day.is_working:
                errors.append(f"Fixed activity {fa} is placed on non-working day {fa.day.name}.")
            if fa.period.is_break:
                errors.append(f"Fixed activity {fa} is placed during break {fa.period.label}.")
            if fa.day_id in allowed_nums_by_day and fa.period.period_number not in allowed_nums_by_day[fa.day_id]:
                errors.append(
                    f"Fixed activity {fa} is placed on {fa.day.name} period {fa.period.period_number}, "
                    f"which is outside the configured working periods for that day."
                )

    # Deduplicate while preserving order
    seen = set()
    unique_errors = []
    for err in errors:
        if err not in seen:
            seen.add(err)
            unique_errors.append(err)
    return unique_errors
