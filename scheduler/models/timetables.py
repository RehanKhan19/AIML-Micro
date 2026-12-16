from django.core.validators import MinValueValidator
from django.db import models

from .academics import Section, Semester
from .allocations import Allocation
from .calendar import Period, WorkingDay
from .resources import Room


class Timetable(models.Model):
    """Generated or manually edited timetable version."""

    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("FINAL", "Final"),
    ]
    GENERATION_STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("RUNNING", "Running"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
        ("INFEASIBLE", "Infeasible"),
    ]

    name = models.CharField(max_length=120)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="timetables")
    sections = models.ManyToManyField(Section, related_name="timetables", blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="DRAFT")
    generation_status = models.CharField(max_length=15, choices=GENERATION_STATUS_CHOICES, default="PENDING")
    generation_message = models.TextField(blank=True)
    time_limit_seconds = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1)])
    version_number = models.PositiveIntegerField(default=1)
    solver_stats = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} (v{self.version_number} - {self.get_status_display()})"


class TimetableEntry(models.Model):
    """Single scheduled slot in a timetable."""

    SESSION_TYPE_CHOICES = [
        ("THEORY", "Theory"),
        ("TUTORIAL", "Tutorial"),
        ("LAB", "Lab"),
    ]

    timetable = models.ForeignKey(Timetable, on_delete=models.CASCADE, related_name="entries")
    allocation = models.ForeignKey(Allocation, on_delete=models.CASCADE, related_name="timetable_entries")
    session_type = models.CharField(max_length=12, choices=SESSION_TYPE_CHOICES, default="THEORY")
    day = models.ForeignKey(WorkingDay, on_delete=models.CASCADE, related_name="timetable_entries")
    period = models.ForeignKey(Period, on_delete=models.CASCADE, related_name="timetable_entries")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="timetable_entries")
    is_locked = models.BooleanField(default=False)

    class Meta:
        ordering = ["day__day_order", "period__period_number", "allocation__section"]

    def __str__(self):
        return f"{self.allocation} @ {self.day.name} {self.period.label} in {self.room.code}"
