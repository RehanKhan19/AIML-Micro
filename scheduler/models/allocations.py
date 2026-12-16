from django.core.exceptions import ValidationError
from django.db import models

from .academics import Batch, Section
from .calendar import Period, WorkingDay
from .faculty import Faculty
from .resources import Course, Room


class Allocation(models.Model):
    """Assigns a faculty member to teach a course for a section or a specific batch."""

    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, related_name="allocations")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="allocations")
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="allocations")
    batch = models.ForeignKey(
        Batch,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="allocations",
        help_text=(
            "Batches apply to labs only. Leave blank for whole-section theory/tutorials "
            "or a lab attended by all batches together."
        ),
    )
    combined_group = models.CharField(
        max_length=50,
        blank=True,
        help_text="Allocations with the same combined group code share the same slot and room.",
    )

    class Meta:
        ordering = ["section", "course__code", "batch__name"]
        unique_together = ("faculty", "course", "section", "batch")

    def clean(self):
        if self.batch_id and self.section_id and self.batch.section_id != self.section_id:
            raise ValidationError({"batch": "Selected batch does not belong to the selected section."})
        if self.batch_id and self.course_id and not self.course.lab_hours:
            raise ValidationError({"batch": "Batches can only be selected for courses with lab hours."})

    @property
    def student_strength(self):
        return self.batch.strength if self.batch_id else self.section.strength

    def __str__(self):
        target = f"{self.section} / {self.batch.name}" if self.batch_id else str(self.section)
        return f"{self.course.code} -> {target} ({self.faculty.code})"


class Unavailability(models.Model):
    """Marks a faculty member, room, or section unavailable at a specific day and period."""

    TARGET_CHOICES = [
        ("FACULTY", "Faculty"),
        ("ROOM", "Room"),
        ("SECTION", "Section"),
    ]

    target_type = models.CharField(max_length=15, choices=TARGET_CHOICES, default="FACULTY")
    faculty = models.ForeignKey(
        Faculty, on_delete=models.CASCADE, null=True, blank=True, related_name="unavailabilities"
    )
    room = models.ForeignKey(
        Room, on_delete=models.CASCADE, null=True, blank=True, related_name="unavailabilities"
    )
    section = models.ForeignKey(
        Section, on_delete=models.CASCADE, null=True, blank=True, related_name="unavailabilities"
    )
    day = models.ForeignKey(WorkingDay, on_delete=models.CASCADE, related_name="unavailabilities")
    period = models.ForeignKey(Period, on_delete=models.CASCADE, related_name="unavailabilities")
    reason = models.CharField(max_length=150, blank=True)

    class Meta:
        ordering = ["target_type", "day__day_order", "period__period_number"]
        verbose_name_plural = "Unavailabilities"

    def clean(self):
        if self.target_type == "FACULTY" and not self.faculty_id:
            raise ValidationError({"faculty": "Please select a faculty member."})
        if self.target_type == "ROOM" and not self.room_id:
            raise ValidationError({"room": "Please select a room."})
        if self.target_type == "SECTION" and not self.section_id:
            raise ValidationError({"section": "Please select a section."})

    @property
    def target_display(self):
        if self.target_type == "FACULTY" and self.faculty:
            return str(self.faculty)
        if self.target_type == "ROOM" and self.room:
            return str(self.room)
        if self.target_type == "SECTION" and self.section:
            return str(self.section)
        return self.target_type

    def __str__(self):
        return f"{self.target_display} unavailable on {self.day.name} {self.period.label}"


class FixedActivity(models.Model):
    """Pins an allocation to a specific day and period (and optionally a room)."""

    allocation = models.ForeignKey(Allocation, on_delete=models.CASCADE, related_name="fixed_activities")
    day = models.ForeignKey(WorkingDay, on_delete=models.CASCADE, related_name="fixed_activities")
    period = models.ForeignKey(Period, on_delete=models.CASCADE, related_name="fixed_activities")
    room = models.ForeignKey(
        Room, on_delete=models.SET_NULL, null=True, blank=True, related_name="fixed_activities"
    )
    notes = models.CharField(max_length=150, blank=True)

    class Meta:
        ordering = ["day__day_order", "period__period_number"]
        verbose_name_plural = "Fixed Activities"

    def clean(self):
        if self.period_id and self.period.is_break:
            raise ValidationError({"period": "Cannot fix an activity during a break period."})
        if self.day_id and not self.day.is_working:
            raise ValidationError({"day": "Cannot fix an activity on a non-working day."})

    def __str__(self):
        return f"Fixed: {self.allocation} @ {self.day.name} {self.period.label}"
