from ortools.sat.python import cp_model

from ..models import FixedActivity, Unavailability
from .clashes import Occupancy
from .inputs import ScheduleInputs
from .variables import SlotVariables


def add_availability_constraints(
    model: cp_model.CpModel, inputs: ScheduleInputs, slots: SlotVariables, occupancy: Occupancy
) -> None:
    units_by_faculty = occupancy.units_by_faculty
    section_busy = occupancy.section_busy

    # 4. Unavailability table (always enforced as hard)
    for unavail in Unavailability.objects.select_related("day", "period"):
        if unavail.day_id not in inputs.d_id_to_idx or unavail.period_id not in inputs.p_id_to_idx:
            continue
        d_idx = inputs.d_id_to_idx[unavail.day_id]
        p_idx = inputs.p_id_to_idx[unavail.period_id]
        if unavail.target_type == "FACULTY" and unavail.faculty_id in units_by_faculty:
            for u in units_by_faculty[unavail.faculty_id]:
                if (u, d_idx, p_idx) in slots.occ:
                    model.Add(slots.occ[(u, d_idx, p_idx)] == 0)
        elif unavail.target_type == "ROOM" and unavail.room_id:
            for u in range(len(inputs.units)):
                if (u, d_idx, p_idx, unavail.room_id) in slots.room_occ:
                    model.Add(slots.room_occ[(u, d_idx, p_idx, unavail.room_id)] == 0)
        elif unavail.target_type == "SECTION" and (unavail.section_id, d_idx, p_idx) in section_busy:
            model.Add(section_busy[(unavail.section_id, d_idx, p_idx)] == 0)

    # 4b. Day-specific working periods (half-day support from WorkingDay.working_periods)
    for d_idx, day in enumerate(inputs.working_days):
        allowed_nums = day.get_allowed_period_numbers(inputs.teaching_periods)
        for p_idx in inputs.teaching_p_indices:
            if inputs.all_periods[p_idx].period_number not in allowed_nums:
                for u_idx in range(len(inputs.units)):
                    if (u_idx, d_idx, p_idx) in slots.occ:
                        model.Add(slots.occ[(u_idx, d_idx, p_idx)] == 0)

    # 5. FixedActivity table (always enforced as hard)
    used_fixed_units = set()
    for fa in FixedActivity.objects.select_related("allocation", "day", "period", "room"):
        if fa.day_id not in inputs.d_id_to_idx or fa.period_id not in inputs.p_id_to_idx:
            continue
        d_idx = inputs.d_id_to_idx[fa.day_id]
        p_idx = inputs.p_id_to_idx[fa.period_id]
        matching_u = [
            u_idx
            for u_idx, u in enumerate(inputs.units)
            if u_idx not in used_fixed_units and any(a.id == fa.allocation_id for a in u.allocations)
        ]
        if matching_u:
            u_idx = matching_u[0]
            used_fixed_units.add(u_idx)
            if fa.room_id and (u_idx, d_idx, p_idx, fa.room_id) in slots.x:
                model.Add(slots.x[(u_idx, d_idx, p_idx, fa.room_id)] == 1)
            elif (u_idx, d_idx, p_idx) in slots.occ:
                model.Add(slots.occ[(u_idx, d_idx, p_idx)] == 1)
