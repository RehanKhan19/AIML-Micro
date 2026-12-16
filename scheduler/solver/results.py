from ortools.sat.python import cp_model

from ..models import Timetable, TimetableEntry
from .inputs import ScheduleInputs
from .variables import SlotVariables


def save_result(
    timetable: Timetable,
    solver: cp_model.CpSolver,
    status,
    inputs: ScheduleInputs,
    slots: SlotVariables,
    has_objective: bool,
) -> None:
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        TimetableEntry.objects.filter(timetable=timetable).delete()
        entries_to_create = []
        for u_idx, unit in enumerate(inputs.units):
            for d_idx, day in enumerate(inputs.working_days):
                for s_idx in slots.unit_starts[u_idx]:
                    for r in slots.unit_rooms[u_idx]:
                        if solver.Value(slots.x[(u_idx, d_idx, s_idx, r.id)]) == 1:
                            for offset in range(unit.duration):
                                period = inputs.all_periods[s_idx + offset]
                                for alloc in unit.allocations:
                                    entries_to_create.append(
                                        TimetableEntry(
                                            timetable=timetable,
                                            allocation=alloc,
                                            session_type=unit.session_type,
                                            day=day,
                                            period=period,
                                            room=r,
                                        )
                                    )
        TimetableEntry.objects.bulk_create(entries_to_create)
        timetable.generation_status = "COMPLETED"
        timetable.generation_message = (
            f"Solved ({solver.StatusName(status)}) in {solver.WallTime():.2f}s. "
            f"Created {len(entries_to_create)} timetable entries."
        )
        timetable.solver_stats = {
            "status": solver.StatusName(status),
            "wall_time": round(solver.WallTime(), 2),
            "objective_value": solver.ObjectiveValue() if has_objective else 0,
            "entries_count": len(entries_to_create),
        }
        timetable.save(update_fields=["generation_status", "generation_message", "solver_stats", "updated_at"])
    elif status == cp_model.INFEASIBLE:
        hard_list = [
            f"{c.name} ({c.get_constraint_type_display()}: {c.value or 'enforced'})"
            for c in inputs.enabled_constraints
            if c.is_hard
        ]
        timetable.generation_status = "INFEASIBLE"
        timetable.generation_message = (
            "No feasible timetable exists with the current hard constraints. "
            "Likely conflicting constraints or tight resources:\n- "
            + ("\n- ".join(hard_list) if hard_list else "Built-in clash/room/slot rules are over-constrained.")
        )
        timetable.save(update_fields=["generation_status", "generation_message", "updated_at"])
    else:
        timetable.generation_status = "FAILED"
        timetable.generation_message = f"Solver stopped with status: {solver.StatusName(status)}."
        timetable.save(update_fields=["generation_status", "generation_message", "updated_at"])
