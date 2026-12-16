from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .registry import CRUD_REGISTRY


def _get_crud_cfg(entity: str):
    if entity not in CRUD_REGISTRY:
        raise Http404("Unknown data entity.")
    return CRUD_REGISTRY[entity]


@login_required
def crud_list(request, entity: str):
    cfg = _get_crud_cfg(entity)
    qs = cfg["model"].objects.all()
    query = request.GET.get("q", "").strip()
    if query:
        q_obj = Q()
        for field in cfg["search_fields"]:
            q_obj |= Q(**{f"{field}__icontains": query})
        qs = qs.filter(q_obj).distinct()

    rows = [{"pk": obj.pk, "values": cfg["row_fn"](obj)} for obj in qs]
    return render(
        request,
        "scheduler/crud_list.html",
        {
            "entity": entity,
            "verbose_name": cfg["verbose"],
            "verbose_name_plural": cfg["verbose_plural"],
            "headers": cfg["headers"],
            "rows": rows,
            "query": query,
        },
    )


@login_required
def crud_create(request, entity: str):
    cfg = _get_crud_cfg(entity)
    form_cls = cfg["form"]
    if request.method == "POST":
        form = form_cls(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f"{cfg['verbose']} created successfully.")
            return redirect("crud_list", entity=entity)
    else:
        form = form_cls()
    return render(
        request,
        "scheduler/crud_form.html",
        {
            "entity": entity,
            "verbose_name": cfg["verbose"],
            "action": "Add",
            "form": form,
        },
    )


@login_required
def crud_edit(request, entity: str, pk: int):
    cfg = _get_crud_cfg(entity)
    obj = get_object_or_404(cfg["model"], pk=pk)
    form_cls = cfg["form"]
    if request.method == "POST":
        form = form_cls(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, f"{cfg['verbose']} updated successfully.")
            return redirect("crud_list", entity=entity)
    else:
        form = form_cls(instance=obj)
    return render(
        request,
        "scheduler/crud_form.html",
        {
            "entity": entity,
            "verbose_name": cfg["verbose"],
            "action": "Edit",
            "form": form,
        },
    )


@login_required
def crud_delete(request, entity: str, pk: int):
    cfg = _get_crud_cfg(entity)
    obj = get_object_or_404(cfg["model"], pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, f"{cfg['verbose']} deleted.")
        return redirect("crud_list", entity=entity)
    return render(
        request,
        "scheduler/crud_confirm_delete.html",
        {
            "entity": entity,
            "verbose_name": cfg["verbose"],
            "obj": obj,
        },
    )
