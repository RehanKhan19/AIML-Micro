from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import reverse

from ..models import (
    Allocation,
    Constraint,
    Course,
    Faculty,
    Room,
    Section,
    Semester,
    Timetable,
)


@login_required
def dashboard(request):
    stat_cards = [
        {
            "label": "Semesters",
            "count": Semester.objects.count(),
            "icon": "bi-calendar2-week",
            "url": reverse("crud_list", args=["semester"]),
        },
        {
            "label": "Sections",
            "count": Section.objects.count(),
            "icon": "bi-people",
            "url": reverse("crud_list", args=["section"]),
        },
        {
            "label": "Faculty",
            "count": Faculty.objects.count(),
            "icon": "bi-person-badge",
            "url": reverse("crud_list", args=["faculty"]),
        },
        {
            "label": "Courses",
            "count": Course.objects.count(),
            "icon": "bi-book",
            "url": reverse("crud_list", args=["course"]),
        },
        {
            "label": "Rooms",
            "count": Room.objects.count(),
            "icon": "bi-door-open",
            "url": reverse("crud_list", args=["room"]),
        },
        {
            "label": "Allocations",
            "count": Allocation.objects.count(),
            "icon": "bi-diagram-3",
            "url": reverse("crud_list", args=["allocation"]),
        },
        {
            "label": "Constraints",
            "count": Constraint.objects.filter(enabled=True).count(),
            "icon": "bi-sliders",
            "url": reverse("constraint_list"),
        },
        {
            "label": "Timetables",
            "count": Timetable.objects.count(),
            "icon": "bi-calendar3",
            "url": reverse("timetable_list"),
        },
    ]
    recent_timetables = Timetable.objects.select_related("semester").all()[:5]
    active_constraints = Constraint.objects.filter(enabled=True)[:8]
    return render(
        request,
        "scheduler/dashboard.html",
        {
            "stat_cards": stat_cards,
            "recent_timetables": recent_timetables,
            "active_constraints": active_constraints,
            "hard_constraints_count": Constraint.objects.filter(enabled=True, is_hard=True).count(),
            "soft_constraints_count": Constraint.objects.filter(enabled=True, is_hard=False).count(),
        },
    )
