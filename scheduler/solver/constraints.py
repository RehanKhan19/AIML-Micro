from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List

from ortools.sat.python import cp_model

from ..models import Constraint, Period
from .clashes import Occupancy
from .inputs import ScheduleInputs
from .variables import SlotVariables


def _parse_preferred_periods(value: str, teaching_periods: List[Period]) -> set:
    """Parse MORNING, AFTERNOON, ranges (e.g. 1-4), or comma-separated period numbers."""
    val = (value or "").strip().upper()
    if not teaching_periods:
        return set()
    mid = max(1, len(teaching_periods) // 2)
    if val == "MORNING":
        return {p.period_number for p in teaching_periods[:mid]}
    if val == "AFTERNOON":
        return {p.period_number for p in teaching_periods[mid:]}
    result = set()
    for part in val.split(","):
        part = part.strip()
        if part.isdigit():
            result.add(int(part))
        elif "-" in part:
            bounds = part.split("-", 1)
            if bounds[0].strip().isdigit() and bounds[1].strip().isdigit():
                start_n, end_n = int(bounds[0].strip()), int(bounds[1].strip())
                if start_n <= end_n:
                    result.update(range(start_n, end_n + 1))
    return result


@dataclass
class _Rules:
    model: cp_model.CpModel
    inputs: ScheduleInputs
    slots: SlotVariables
    occupancy: Occupancy
    objective_terms: list = field(default_factory=list)

    def _apply_limit_constraint(self, total_expr, limit: int, is_hard: bool, weight: int, tag: str):
        if is_hard:
            self.model.Add(total_expr <= limit)
        else:
            excess = self.model.NewIntVar(0, 100, f"excess_{tag}")
            self.model.Add(excess >= total_expr - limit)
            self.objective_terms.append(weight * excess)

    def _course_units(self, c, sec):
        sec_units_by_course: Dict[int, List[int]] = defaultdict(list)
        for u_idx, u in enumerate(self.inputs.units):
            if sec.id in u.section_ids:
                if c.target_type == "COURSE" and c.course_id and u.course.id != c.course_id:
                    continue
                sec_units_by_course[u.course.id].append(u_idx)
        return sec_units_by_course.items()

    def faculty_max_weekly_load(self, c: Constraint):
        limit = int(c.value.strip())
        target_fids = (
            [c.faculty_id]
            if c.target_type == "FACULTY" and c.faculty_id
            else list(self.occupancy.units_by_faculty.keys())
        )
        for fid in target_fids:
            if fid not in self.occupancy.units_by_faculty:
                continue
            total = sum(
                self.slots.occ[(u, d_idx, p_idx)]
                for u in self.occupancy.units_by_faculty[fid]
                for d_idx in range(len(self.inputs.working_days))
                for p_idx in self.inputs.teaching_p_indices
                if (u, d_idx, p_idx) in self.slots.occ
            )
            self._apply_limit_constraint(total, limit, c.is_hard, c.weight, f"fwl_{c.id}_{fid}")

    def faculty_max_daily_load(self, c: Constraint):
        limit = int(c.value.strip())
        target_fids = (
            [c.faculty_id]
            if c.target_type == "FACULTY" and c.faculty_id
            else list(self.occupancy.units_by_faculty.keys())
        )
        for fid in target_fids:
            if fid not in self.occupancy.units_by_faculty:
                continue
            for d_idx in range(len(self.inputs.working_days)):
                daily = sum(
                    self.slots.occ[(u, d_idx, p_idx)]
                    for u in self.occupancy.units_by_faculty[fid]
                    for p_idx in self.inputs.teaching_p_indices
                    if (u, d_idx, p_idx) in self.slots.occ
                )
                self._apply_limit_constraint(daily, limit, c.is_hard, c.weight, f"fdl_{c.id}_{fid}_{d_idx}")

    def faculty_max_consecutive(self, c: Constraint):
        limit = int(c.value.strip())
        target_fids = (
            [c.faculty_id]
            if c.target_type == "FACULTY" and c.faculty_id
            else list(self.occupancy.units_by_faculty.keys())
        )
        window = limit + 1
        if len(self.inputs.teaching_p_indices) >= window:
            for fid in target_fids:
                if fid not in self.occupancy.units_by_faculty:
                    continue
                for d_idx in range(len(self.inputs.working_days)):
                    for w_start in range(len(self.inputs.teaching_p_indices) - window + 1):
                        w_indices = self.inputs.teaching_p_indices[w_start : w_start + window]
                        w_sum = sum(
                            self.slots.occ[(u, d_idx, p_idx)]
                            for u in self.occupancy.units_by_faculty[fid]
                            for p_idx in w_indices
                            if (u, d_idx, p_idx) in self.slots.occ
                        )
                        self._apply_limit_constraint(
                            w_sum, limit, c.is_hard, c.weight, f"fcon_{c.id}_{fid}_{d_idx}_{w_start}"
                        )

    def section_max_consecutive(self, c: Constraint):
        limit = int(c.value.strip())
        target_secs = [c.section] if c.target_type == "SECTION" and c.section else self.inputs.sections
        window = limit + 1
        if len(self.inputs.teaching_p_indices) >= window:
            for sec in target_secs:
                for d_idx in range(len(self.inputs.working_days)):
                    for w_start in range(len(self.inputs.teaching_p_indices) - window + 1):
                        w_indices = self.inputs.teaching_p_indices[w_start : w_start + window]
                        w_sum = sum(self.occupancy.section_busy[(sec.id, d_idx, p_idx)] for p_idx in w_indices)
                        self._apply_limit_constraint(
                            w_sum, limit, c.is_hard, c.weight, f"scon_{c.id}_{sec.id}_{d_idx}_{w_start}"
                        )

    def course_max_per_day(self, c: Constraint):
        spread = c.constraint_type == "SPREAD_COURSES"
        limit = 1 if spread else int(c.value.strip())
        tag = "spr" if spread else "cmpd"
        for sec in self.inputs.sections:
            for cid, u_indices in self._course_units(c, sec):
                for d_idx in range(len(self.inputs.working_days)):
                    starts_today = sum(
                        self.slots.x[(u, d_idx, s, r.id)]
                        for u in u_indices
                        for s in self.slots.unit_starts[u]
                        for r in self.slots.unit_rooms[u]
                    )
                    self._apply_limit_constraint(
                        starts_today, limit, c.is_hard, c.weight, f"{tag}_{c.id}_{sec.id}_{cid}_{d_idx}"
                    )

    def preferred_periods(self, c: Constraint):
        pref_nums = _parse_preferred_periods(c.value, self.inputs.teaching_periods)
        if not pref_nums:
            return
        for u_idx, u in enumerate(self.inputs.units):
            if c.constraint_type == "COURSE_PREFERRED_PERIODS":
                if c.target_type == "COURSE" and c.course_id and u.course.id != c.course_id:
                    continue
            else:
                if c.target_type == "FACULTY" and c.faculty_id and u.faculty_id != c.faculty_id:
                    continue
            for d_idx in range(len(self.inputs.working_days)):
                for p_idx in self.inputs.teaching_p_indices:
                    if (
                        self.inputs.all_periods[p_idx].period_number not in pref_nums
                        and (u_idx, d_idx, p_idx) in self.slots.occ
                    ):
                        if c.is_hard:
                            self.model.Add(self.slots.occ[(u_idx, d_idx, p_idx)] == 0)
                        else:
                            self.objective_terms.append(c.weight * self.slots.occ[(u_idx, d_idx, p_idx)])

    def minimise_section_gaps(self, c: Constraint):
        target_secs = [c.section] if c.target_type == "SECTION" and c.section else self.inputs.sections
        gap_vars = []
        for sec in target_secs:
            for d_idx in range(len(self.inputs.working_days)):
                n_p = len(self.inputs.teaching_p_indices)
                for i in range(1, n_p - 1):
                    p_idx = self.inputs.teaching_p_indices[i]
                    has_before = self.model.NewBoolVar(f"hb_{c.id}_{sec.id}_{d_idx}_{i}")
                    has_after = self.model.NewBoolVar(f"ha_{c.id}_{sec.id}_{d_idx}_{i}")
                    self.model.AddMaxEquality(
                        has_before,
                        [
                            self.occupancy.section_busy[(sec.id, d_idx, self.inputs.teaching_p_indices[j])]
                            for j in range(0, i)
                        ],
                    )
                    self.model.AddMaxEquality(
                        has_after,
                        [
                            self.occupancy.section_busy[(sec.id, d_idx, self.inputs.teaching_p_indices[j])]
                            for j in range(i + 1, n_p)
                        ],
                    )
                    is_gap = self.model.NewBoolVar(f"gap_{c.id}_{sec.id}_{d_idx}_{i}")
                    self.model.Add(
                        is_gap >= has_before + has_after - self.occupancy.section_busy[(sec.id, d_idx, p_idx)] - 1
                    )
                    gap_vars.append(is_gap)
        if gap_vars:
            if c.is_hard:
                limit = int(c.value.strip()) if c.value and c.value.strip().isdigit() else 0
                self.model.Add(sum(gap_vars) <= limit)
            else:
                self.objective_terms.append(c.weight * sum(gap_vars))

    def balance_daily_load(self, c: Constraint):
        target_secs = [c.section] if c.target_type == "SECTION" and c.section else self.inputs.sections
        for sec in target_secs:
            daily_loads = []
            for d_idx in range(len(self.inputs.working_days)):
                dl = self.model.NewIntVar(0, len(self.inputs.teaching_p_indices), f"sdl_{c.id}_{sec.id}_{d_idx}")
                self.model.Add(
                    dl
                    == sum(
                        self.occupancy.section_busy[(sec.id, d_idx, p_idx)]
                        for p_idx in self.inputs.teaching_p_indices
                    )
                )
                daily_loads.append(dl)
            if len(daily_loads) > 1:
                max_d = self.model.NewIntVar(0, len(self.inputs.teaching_p_indices), f"smax_{c.id}_{sec.id}")
                min_d = self.model.NewIntVar(0, len(self.inputs.teaching_p_indices), f"smin_{c.id}_{sec.id}")
                self.model.AddMaxEquality(max_d, daily_loads)
                self.model.AddMinEquality(min_d, daily_loads)
                diff = self.model.NewIntVar(0, len(self.inputs.teaching_p_indices), f"sdiff_{c.id}_{sec.id}")
                self.model.Add(diff == max_d - min_d)
                if c.is_hard:
                    limit = int(c.value.strip()) if c.value and c.value.strip().isdigit() else 2
                    self.model.Add(diff <= limit)
                else:
                    self.objective_terms.append(c.weight * diff)

    def minimise_room_changes(self, c: Constraint):
        target_secs = [c.section] if c.target_type == "SECTION" and c.section else self.inputs.sections
        for sec in target_secs:
            sec_units = [
                u_idx
                for u_idx, u in enumerate(self.inputs.units)
                if sec.id in u.section_ids and u.session_type != "LAB"
            ]
            for d_idx in range(len(self.inputs.working_days)):
                rooms_used_today = []
                for r in self.inputs.rooms:
                    r_vars = [
                        self.slots.room_occ[(u, d_idx, p_idx, r.id)]
                        for u in sec_units
                        for p_idx in self.inputs.teaching_p_indices
                        if (u, d_idx, p_idx, r.id) in self.slots.room_occ
                    ]
                    if r_vars:
                        ru = self.model.NewBoolVar(f"ru_{c.id}_{sec.id}_{d_idx}_{r.id}")
                        self.model.AddMaxEquality(ru, r_vars)
                        rooms_used_today.append(ru)
                if len(rooms_used_today) > 1:
                    extra = self.model.NewIntVar(0, len(rooms_used_today), f"rextra_{c.id}_{sec.id}_{d_idx}")
                    self.model.Add(extra >= sum(rooms_used_today) - 1)
                    self.objective_terms.append(c.weight * extra)

    def avoid_repeated_last_period(self, c: Constraint):
        last_p_idx = self.inputs.teaching_p_indices[-1]
        limit = int(c.value.strip()) if c.value and c.value.strip().isdigit() else 1
        for sec in self.inputs.sections:
            for cid, u_indices in self._course_units(c, sec):
                last_count = sum(
                    self.slots.occ[(u, d_idx, last_p_idx)]
                    for u in u_indices
                    for d_idx in range(len(self.inputs.working_days))
                    if (u, d_idx, last_p_idx) in self.slots.occ
                )
                self._apply_limit_constraint(
                    last_count, limit, c.is_hard, c.weight, f"lastp_{c.id}_{sec.id}_{cid}"
                )


def apply_user_constraints(
    model: cp_model.CpModel, inputs: ScheduleInputs, slots: SlotVariables, occupancy: Occupancy
) -> bool:
    """Apply configured rules and return whether a weighted objective was set."""
    rules = _Rules(model, inputs, slots, occupancy)
    handlers = {
        "FACULTY_MAX_WEEKLY_LOAD": rules.faculty_max_weekly_load,
        "FACULTY_MAX_DAILY_LOAD": rules.faculty_max_daily_load,
        "FACULTY_MAX_CONSECUTIVE": rules.faculty_max_consecutive,
        "SECTION_MAX_CONSECUTIVE": rules.section_max_consecutive,
        "COURSE_MAX_PER_DAY": rules.course_max_per_day,
        "COURSE_PREFERRED_PERIODS": rules.preferred_periods,
        "FACULTY_PREFERRED": rules.preferred_periods,
        "MINIMISE_SECTION_GAPS": rules.minimise_section_gaps,
        "SPREAD_COURSES": rules.course_max_per_day,
        "BALANCE_DAILY_LOAD": rules.balance_daily_load,
        "MINIMISE_ROOM_CHANGES": rules.minimise_room_changes,
        "AVOID_REPEATED_LAST_PERIOD": rules.avoid_repeated_last_period,
    }
    for constraint in inputs.enabled_constraints:
        handler = handlers.get(constraint.constraint_type)
        if handler:
            handler(constraint)

    if rules.objective_terms:
        model.Minimize(sum(rules.objective_terms))
    return bool(rules.objective_terms)
