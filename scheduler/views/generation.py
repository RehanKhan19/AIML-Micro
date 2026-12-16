import threading

from django.contrib.auth.decorators import login_required
from django.db import connections
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import TimetableGenerateForm
from ..models import Constraint, Section, Semester, Timetable
from ..solver import generate_timetable as run_cp_sat_solver
from ..solver import run_prechecks


def _run_solver_thread(timetable_id: int):
    try:
        run_cp_sat_solver(timetable_id)
    finally:
        connections.close_all()


@login_required
def generate_timetable_view(request):
    active_constraints = Constraint.objects.filter(enabled=True)
    if request.method == "POST":
        form = TimetableGenerateForm(request.POST)
        if form.is_valid():
            sections = list(form.cleaned_data["sections"])
            precheck_errors = run_prechecks(sections)
            if precheck_errors:
                return render(
                    request,
                    "scheduler/generate_timetable.html",
                    {
                        "form": form,
                        "active_constraints": active_constraints,
                        "precheck_errors": precheck_errors,
                    },
                )
            next_ver = (
                Timetable.objects.order_by("-version_number").values_list("version_number", flat=True).first() or 0
            ) + 1
            tt = Timetable.objects.create(
                name=form.cleaned_data["name"],
                semester=form.cleaned_data["semester"],
                time_limit_seconds=form.cleaned_data["time_limit_seconds"],
                version_number=next_ver,
                generation_status="PENDING",
                generation_message="Queued for background generation...",
            )
            tt.sections.set(sections)
            thread = threading.Thread(target=_run_solver_thread, args=(tt.id,), daemon=True)
            thread.start()
            return redirect("timetable_detail", pk=tt.id)
    else:
        default_sem = Semester.objects.filter(is_active=True).first() or Semester.objects.first()
        form = TimetableGenerateForm(
            initial={
                "semester": default_sem,
                "sections": Section.objects.all(),
            }
        )
    return render(
        request,
        "scheduler/generate_timetable.html",
        {
            "form": form,
            "active_constraints": active_constraints,
            "precheck_errors": [],
        },
    )


@login_required
def timetable_status_api(request, pk: int):
    tt = get_object_or_404(Timetable, pk=pk)
    return JsonResponse(
        {
            "id": tt.id,
            "generation_status": tt.generation_status,
            "generation_message": tt.generation_message,
            "solver_stats": tt.solver_stats,
        }
    )
