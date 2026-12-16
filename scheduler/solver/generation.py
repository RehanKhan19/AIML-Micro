from ortools.sat.python import cp_model

from ..models import Timetable
from .availability import add_availability_constraints
from .clashes import add_clash_constraints
from .constraints import apply_user_constraints
from .inputs import load_inputs
from .prechecks import run_prechecks
from .results import save_result
from .variables import build_variables


def generate_timetable(timetable_id: int) -> None:
    """Solve the timetable for the given Timetable ID and persist TimetableEntry rows."""
    timetable = Timetable.objects.get(id=timetable_id)
    timetable.generation_status = "RUNNING"
    timetable.generation_message = "Running pre-checks..."
    timetable.save(update_fields=["generation_status", "generation_message", "updated_at"])

    sections = list(timetable.sections.select_related("semester").all())
    precheck_errors = run_prechecks(sections)
    if precheck_errors:
        timetable.generation_status = "FAILED"
        timetable.generation_message = "Pre-check failed:\n- " + "\n- ".join(precheck_errors)
        timetable.save(update_fields=["generation_status", "generation_message", "updated_at"])
        return

    inputs = load_inputs(sections)
    model = cp_model.CpModel()
    slots = build_variables(model, inputs)
    occupancy = add_clash_constraints(model, inputs, slots)
    add_availability_constraints(model, inputs, slots, occupancy)
    has_objective = apply_user_constraints(model, inputs, slots, occupancy)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = float(timetable.time_limit_seconds)
    solver.parameters.num_search_workers = 4

    status = solver.Solve(model)
    save_result(timetable, solver, status, inputs, slots, has_objective)
