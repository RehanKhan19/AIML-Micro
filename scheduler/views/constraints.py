from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import ConstraintForm
from ..models import Constraint


@login_required
def constraint_list(request):
    query = request.GET.get("q", "").strip()
    qs = Constraint.objects.select_related("faculty", "section", "course", "allocation", "room").all()
    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(constraint_type__icontains=query) | Q(value__icontains=query))
    return render(request, "scheduler/constraint_list.html", {"constraints": qs, "query": query})


@login_required
def constraint_create(request):
    if request.method == "POST":
        form = ConstraintForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Constraint added successfully.")
            return redirect("constraint_list")
    else:
        form = ConstraintForm()
    return render(request, "scheduler/constraint_form.html", {"form": form, "action": "Add"})


@login_required
def constraint_edit(request, pk: int):
    obj = get_object_or_404(Constraint, pk=pk)
    if request.method == "POST":
        form = ConstraintForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Constraint updated successfully.")
            return redirect("constraint_list")
    else:
        form = ConstraintForm(instance=obj)
    return render(request, "scheduler/constraint_form.html", {"form": form, "action": "Edit"})


@login_required
def constraint_toggle(request, pk: int):
    if request.method == "POST":
        obj = get_object_or_404(Constraint, pk=pk)
        obj.enabled = not obj.enabled
        obj.save(update_fields=["enabled"])
        state = "enabled" if obj.enabled else "disabled"
        messages.info(request, f"Constraint '{obj.name}' {state}.")
    return redirect("constraint_list")


@login_required
def constraint_delete(request, pk: int):
    obj = get_object_or_404(Constraint, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Constraint deleted.")
        return redirect("constraint_list")
    return render(
        request,
        "scheduler/crud_confirm_delete.html",
        {"entity": "constraint", "verbose_name": "Constraint", "obj": obj},
    )
