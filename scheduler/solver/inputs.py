from dataclasses import dataclass

from ..models import Constraint, Period, Room, Section, WorkingDay
from .sessions import SessionUnit, build_session_units


@dataclass
class ScheduleInputs:
    """Ordered model inputs and the indices used by all constraint builders."""

    sections: list[Section]
    working_days: list[WorkingDay]
    all_periods: list[Period]
    teaching_periods: list[Period]
    teaching_p_indices: list[int]
    p_id_to_idx: dict[int, int]
    d_id_to_idx: dict[int, int]
    rooms: list[Room]
    units: list[SessionUnit]
    enabled_constraints: list[Constraint]


def load_inputs(sections: list[Section]) -> ScheduleInputs:
    working_days = list(WorkingDay.objects.filter(is_working=True).order_by("day_order"))
    all_periods = list(Period.objects.order_by("period_number"))
    teaching_periods = [p for p in all_periods if not p.is_break]
    teaching_p_indices = [idx for idx, p in enumerate(all_periods) if not p.is_break]
    p_id_to_idx = {p.id: idx for idx, p in enumerate(all_periods)}
    d_id_to_idx = {d.id: idx for idx, d in enumerate(working_days)}

    rooms = list(Room.objects.all())
    units = build_session_units(sections)
    enabled_constraints = list(
        Constraint.objects.filter(enabled=True).select_related(
            "faculty", "section", "course", "allocation", "room"
        )
    )
    return ScheduleInputs(
        sections=sections,
        working_days=working_days,
        all_periods=all_periods,
        teaching_periods=teaching_periods,
        teaching_p_indices=teaching_p_indices,
        p_id_to_idx=p_id_to_idx,
        d_id_to_idx=d_id_to_idx,
        rooms=rooms,
        units=units,
        enabled_constraints=enabled_constraints,
    )
