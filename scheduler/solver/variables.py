from dataclasses import dataclass
from typing import Dict, List, Tuple

from ortools.sat.python import cp_model

from ..models import Room
from .inputs import ScheduleInputs
from .sessions import _get_matching_rooms


@dataclass
class SlotVariables:
    """x keys are (unit, day, start, room). Occupancy covers every period in a block."""

    unit_rooms: dict[int, list[Room]]
    unit_starts: dict[int, list[int]]
    x: dict[tuple[int, int, int, int], cp_model.IntVar]
    occ: dict[tuple[int, int, int], cp_model.IntVar]
    room_occ: dict[tuple[int, int, int, int], cp_model.IntVar]


def build_variables(model: cp_model.CpModel, inputs: ScheduleInputs) -> SlotVariables:
    # Eligible rooms & start periods per unit
    unit_rooms: Dict[int, List[Room]] = {}
    unit_starts: Dict[int, List[int]] = {}
    x: Dict[Tuple[int, int, int, int], cp_model.IntVar] = {}

    for u_idx, unit in enumerate(inputs.units):
        matching_rooms = _get_matching_rooms(unit, inputs.rooms)
        unit_rooms[u_idx] = matching_rooms

        starts = []
        for idx in range(len(inputs.all_periods) - unit.duration + 1):
            block = inputs.all_periods[idx : idx + unit.duration]
            if all(not p.is_break for p in block):
                starts.append(idx)
        unit_starts[u_idx] = starts

        for d_idx in range(len(inputs.working_days)):
            for p_idx in starts:
                for r in matching_rooms:
                    x[(u_idx, d_idx, p_idx, r.id)] = model.NewBoolVar(f"x_{u_idx}_{d_idx}_{p_idx}_{r.id}")

        # Exact weekly hours: each session unit must be scheduled exactly once
        model.Add(
            sum(
                x[(u_idx, d_idx, p_idx, r.id)]
                for d_idx in range(len(inputs.working_days))
                for p_idx in starts
                for r in matching_rooms
            )
            == 1
        )

    # Helper occupancy variables: occ[(u_idx, d_idx, p_idx)]
    occ: Dict[Tuple[int, int, int], cp_model.IntVar] = {}
    room_occ: Dict[Tuple[int, int, int, int], cp_model.IntVar] = {}

    for u_idx, unit in enumerate(inputs.units):
        for d_idx in range(len(inputs.working_days)):
            for p_idx in inputs.teaching_p_indices:
                covering_starts = [s for s in unit_starts[u_idx] if s <= p_idx < s + unit.duration]
                if covering_starts:
                    o_var = model.NewBoolVar(f"occ_{u_idx}_{d_idx}_{p_idx}")
                    model.Add(
                        o_var
                        == sum(x[(u_idx, d_idx, s, r.id)] for s in covering_starts for r in unit_rooms[u_idx])
                    )
                    occ[(u_idx, d_idx, p_idx)] = o_var

                    for r in unit_rooms[u_idx]:
                        ro_var = model.NewBoolVar(f"rocc_{u_idx}_{d_idx}_{p_idx}_{r.id}")
                        model.Add(ro_var == sum(x[(u_idx, d_idx, s, r.id)] for s in covering_starts))
                        room_occ[(u_idx, d_idx, p_idx, r.id)] = ro_var
    return SlotVariables(
        unit_rooms=unit_rooms,
        unit_starts=unit_starts,
        x=x,
        occ=occ,
        room_occ=room_occ,
    )
