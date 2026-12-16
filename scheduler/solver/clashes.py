from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Tuple

from ortools.sat.python import cp_model

from .inputs import ScheduleInputs
from .variables import SlotVariables


@dataclass
class Occupancy:
    units_by_faculty: dict[int, list[int]]
    section_busy: dict[tuple[int, int, int], cp_model.IntVar]


def add_clash_constraints(model: cp_model.CpModel, inputs: ScheduleInputs, slots: SlotVariables) -> Occupancy:
    # 1. Faculty clashes
    units_by_faculty: Dict[int, List[int]] = defaultdict(list)
    for u_idx, unit in enumerate(inputs.units):
        units_by_faculty[unit.faculty_id].append(u_idx)

    for fid, u_indices in units_by_faculty.items():
        faculty = inputs.units[u_indices[0]].allocations[0].faculty
        weekly_max = faculty.weekly_max_hours
        if weekly_max is None:
            raise ValueError(f"Faculty {faculty} has no configured weekly maximum.")
        total_weekly = sum(
            slots.occ[(u_idx, d_idx, p_idx)]
            for u_idx in u_indices
            for d_idx in range(len(inputs.working_days))
            for p_idx in inputs.teaching_p_indices
            if (u_idx, d_idx, p_idx) in slots.occ
        )
        model.Add(total_weekly <= weekly_max)

    for fid, u_indices in units_by_faculty.items():
        for d_idx in range(len(inputs.working_days)):
            for p_idx in inputs.teaching_p_indices:
                vars_here = [slots.occ[(u, d_idx, p_idx)] for u in u_indices if (u, d_idx, p_idx) in slots.occ]
                if len(vars_here) > 1:
                    model.Add(sum(vars_here) <= 1)

    # 2. Room clashes
    for r in inputs.rooms:
        for d_idx in range(len(inputs.working_days)):
            for p_idx in inputs.teaching_p_indices:
                vars_here = [
                    slots.room_occ[(u_idx, d_idx, p_idx, r.id)]
                    for u_idx in range(len(inputs.units))
                    if (u_idx, d_idx, p_idx, r.id) in slots.room_occ
                ]
                if len(vars_here) > 1:
                    model.Add(sum(vars_here) <= 1)

    # 3. Section, Batch, and Elective Group clashes
    section_busy: Dict[Tuple[int, int, int], cp_model.IntVar] = {}
    for sec in inputs.sections:
        sec_units = [u_idx for u_idx, u in enumerate(inputs.units) if sec.id in u.section_ids]
        whole_regular = [
            u for u in sec_units if inputs.units[u].batch_id is None and not inputs.units[u].elective_group
        ]
        elec_by_group_course: Dict[str, Dict[int, List[int]]] = defaultdict(lambda: defaultdict(list))
        batch_units: Dict[int, List[int]] = defaultdict(list)

        for u in sec_units:
            if inputs.units[u].batch_id is None and inputs.units[u].elective_group:
                elec_by_group_course[inputs.units[u].elective_group][inputs.units[u].course.id].append(u)
            elif inputs.units[u].batch_id is not None:
                batch_units[inputs.units[u].batch_id].append(u)

        for d_idx in range(len(inputs.working_days)):
            for p_idx in inputs.teaching_p_indices:
                whole_terms = [
                    slots.occ[(u, d_idx, p_idx)] for u in whole_regular if (u, d_idx, p_idx) in slots.occ
                ]

                for eg, course_map in elec_by_group_course.items():
                    eg_var = model.NewBoolVar(f"eg_{sec.id}_{eg}_{d_idx}_{p_idx}")
                    for cid, c_units in course_map.items():
                        c_vars = [slots.occ[(u, d_idx, p_idx)] for u in c_units if (u, d_idx, p_idx) in slots.occ]
                        model.Add(sum(c_vars) == eg_var)
                    whole_terms.append(eg_var)

                whole_occ = model.NewBoolVar(f"whole_{sec.id}_{d_idx}_{p_idx}")
                model.Add(whole_occ == sum(whole_terms))

                batch_occs = []
                for bid, b_units in batch_units.items():
                    b_occ = model.NewBoolVar(f"batch_{sec.id}_{bid}_{d_idx}_{p_idx}")
                    b_vars = [slots.occ[(u, d_idx, p_idx)] for u in b_units if (u, d_idx, p_idx) in slots.occ]
                    model.Add(b_occ == sum(b_vars))
                    # No batch lab while its whole section has theory/regular/elective
                    model.Add(whole_occ + b_occ <= 1)
                    batch_occs.append(b_occ)

                sec_b = model.NewBoolVar(f"secbusy_{sec.id}_{d_idx}_{p_idx}")
                if batch_occs:
                    model.AddMaxEquality(sec_b, [whole_occ] + batch_occs)
                else:
                    model.Add(sec_b == whole_occ)
                section_busy[(sec.id, d_idx, p_idx)] = sec_b

    return Occupancy(units_by_faculty, section_busy)
