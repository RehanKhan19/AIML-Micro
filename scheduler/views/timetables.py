from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import TimetableEntryEditForm
from ..models import Faculty, Period, Room, Timetable, TimetableEntry, WorkingDay
from ..validators import validate_entry_change


@login_required
def timetable_list(request):
    timetables = Timetable.objects.select_related("semester").prefetch_related("sections").all()
    return render(request, "scheduler/timetable_list.html", {"timetables": timetables})


@login_required
def timetable_set_status(request, pk: int):
    if request.method == "POST":
        tt = get_object_or_404(Timetable, pk=pk)
        new_status = request.POST.get("status")
        if new_status in ("DRAFT", "FINAL"):
            if new_status == "FINAL":
                Timetable.objects.filter(semester=tt.semester, status="FINAL").update(status="DRAFT")
            tt.status = new_status
            tt.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Timetable '{tt.name}' marked as {tt.get_status_display()}.")
    return redirect("timetable_detail", pk=pk)


@login_required
def timetable_delete(request, pk: int):
    tt = get_object_or_404(Timetable, pk=pk)
    if request.method == "POST":
        tt.delete()
        messages.success(request, "Timetable deleted.")
        return redirect("timetable_list")
    return render(
        request,
        "scheduler/crud_confirm_delete.html",
        {"entity": "timetable", "verbose_name": "Timetable", "obj": tt},
    )


@login_required
def timetable_detail(request, pk: int):
    tt = get_object_or_404(Timetable.objects.select_related("semester"), pk=pk)
    view_mode = request.GET.get("view", "section")
    target_id = request.GET.get("target")

    working_days = list(WorkingDay.objects.filter(is_working=True).order_by("day_order"))
    all_periods = list(Period.objects.order_by("period_number"))
    entries_qs = TimetableEntry.objects.filter(timetable=tt).select_related(
        "allocation__course",
        "allocation__faculty",
        "allocation__section",
        "allocation__batch",
        "room",
        "day",
        "period",
    )

    sections = list(tt.sections.select_related("semester").all())
    faculties = list(
        Faculty.objects.filter(id__in=entries_qs.values_list("allocation__faculty_id", flat=True)).distinct()
    )
    rooms = list(Room.objects.filter(id__in=entries_qs.values_list("room_id", flat=True)).distinct())

    selected_label = ""
    filtered_entries = []
    target_options = []

    if view_mode == "faculty":
        target_options = [(f.id, str(f)) for f in faculties]
        sel_id = int(target_id) if target_id and target_id.isdigit() else (faculties[0].id if faculties else None)
        if sel_id:
            filtered_entries = entries_qs.filter(allocation__faculty_id=sel_id)
            selected_label = next((lbl for oid, lbl in target_options if oid == sel_id), "")
    elif view_mode == "room":
        target_options = [(r.id, str(r)) for r in rooms]
        sel_id = int(target_id) if target_id and target_id.isdigit() else (rooms[0].id if rooms else None)
        if sel_id:
            filtered_entries = entries_qs.filter(room_id=sel_id)
            selected_label = next((lbl for oid, lbl in target_options if oid == sel_id), "")
    else:
        view_mode = "section"
        target_options = [(s.id, str(s)) for s in sections]
        sel_id = int(target_id) if target_id and target_id.isdigit() else (sections[0].id if sections else None)
        if sel_id:
            filtered_entries = entries_qs.filter(allocation__section_id=sel_id)
            selected_label = next((lbl for oid, lbl in target_options if oid == sel_id), "")

    grid = defaultdict(list)
    for e in filtered_entries:
        grid[(e.period_id, e.day_id)].append(e)

    # Build template-friendly rows (days vertical on left, periods horizontal on top)
    grid_rows = []
    for d in working_days:
        cells = [{"period": p, "entries": grid.get((p.id, d.id), [])} for p in all_periods]
        grid_rows.append({"day": d, "cells": cells})

    return render(
        request,
        "scheduler/timetable_detail.html",
        {
            "timetable": tt,
            "view_mode": view_mode,
            "target_options": target_options,
            "selected_target_id": sel_id if target_options else None,
            "selected_label": selected_label,
            "all_periods": all_periods,
            "grid_rows": grid_rows,
        },
    )


@login_required
def timetable_entry_edit(request, entry_id: int):
    entry = get_object_or_404(
        TimetableEntry.objects.select_related(
            "timetable",
            "allocation__course",
            "allocation__faculty",
            "allocation__section",
            "allocation__batch",
            "day",
            "period",
            "room",
        ),
        pk=entry_id,
    )
    if request.method == "POST":
        form = TimetableEntryEditForm(request.POST, instance=entry)
        if form.is_valid():
            new_day = form.cleaned_data["day"]
            new_period = form.cleaned_data["period"]
            new_room = form.cleaned_data["room"]
            violations = validate_entry_change(entry, new_day, new_period, new_room)
            if violations:
                for v in violations:
                    form.add_error(None, v)
            else:
                form.save()
                messages.success(request, "Timetable entry updated successfully.")
                return redirect("timetable_detail", pk=entry.timetable_id)
    else:
        form = TimetableEntryEditForm(instance=entry)
    return render(
        request,
        "scheduler/timetable_entry_edit.html",
        {"entry": entry, "form": form},
    )
