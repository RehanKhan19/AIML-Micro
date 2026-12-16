from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from .academics import Semester


class Room(models.Model):
    """Classroom, laboratory, or seminar hall."""

    ROOM_TYPE_CHOICES = [
        ("THEORY", "Theory Classroom"),
        ("LAB", "Laboratory"),
        ("SEMINAR", "Seminar Hall"),
    ]

    name = models.CharField(max_length=80)
    code = models.CharField(max_length=20, unique=True)
    room_type = models.CharField(max_length=15, choices=ROOM_TYPE_CHOICES, default="THEORY")
    capacity = models.PositiveIntegerField(default=60, validators=[MinValueValidator(1)])
    equipment = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated equipment tags (e.g., projector, computers, oscilloscope)",
    )
    building = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["room_type", "code"]

    def equipment_set(self):
        """Return normalized set of available equipment tags."""
        return {item.strip().lower() for item in self.equipment.split(",") if item.strip()}

    def __str__(self):
        return f"{self.code} ({self.get_room_type_display()}, cap {self.capacity})"


class Course(models.Model):
    """Course/subject with weekly theory, tutorial, and lab hours."""

    ROOM_TYPE_CHOICES = Room.ROOM_TYPE_CHOICES

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="courses")
    theory_hours = models.PositiveIntegerField(default=3)
    tutorial_hours = models.PositiveIntegerField(default=0)
    lab_hours = models.PositiveIntegerField(default=0)
    lab_block_length = models.PositiveIntegerField(
        default=2,
        validators=[MinValueValidator(1)],
        help_text="Number of consecutive periods per lab session",
    )
    elective_group = models.CharField(
        max_length=50,
        blank=True,
        help_text="Courses with the same elective group share a timetable slot",
    )
    required_room_type = models.CharField(max_length=15, choices=ROOM_TYPE_CHOICES, default="THEORY")
    required_equipment = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated required equipment tags",
    )

    class Meta:
        ordering = ["code"]

    def clean(self):
        if self.theory_hours + self.tutorial_hours + self.lab_hours == 0:
            raise ValidationError("A course must have at least 1 weekly hour (theory, tutorial, or lab).")
        if self.lab_hours > 0 and self.lab_hours % self.lab_block_length != 0:
            raise ValidationError(
                {
                    "lab_block_length": (
                        f"Lab hours ({self.lab_hours}) must be divisible by lab block length ({self.lab_block_length})."
                    )
                }
            )

    @property
    def total_hours(self):
        return self.theory_hours + self.tutorial_hours + self.lab_hours

    def required_equipment_set(self):
        """Return normalized set of required equipment tags."""
        return {item.strip().lower() for item in self.required_equipment.split(",") if item.strip()}

    def __str__(self):
        return f"{self.code} - {self.name}"
