from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from .academics import Section
from .allocations import Allocation
from .faculty import Faculty
from .resources import Course, Room


class Constraint(models.Model):
    """User-defined scheduling constraint configurable as hard or weighted soft."""

    CONSTRAINT_TYPE_CHOICES = [
        ("FACULTY_UNAVAILABLE", "Faculty Unavailable Slots"),
        ("FACULTY_PREFERRED", "Faculty Preferred Slots"),
        ("FACULTY_MAX_WEEKLY_LOAD", "Maximum Weekly Load per Faculty"),
        ("FACULTY_MAX_DAILY_LOAD", "Maximum Daily Load per Faculty"),
        ("FACULTY_MAX_CONSECUTIVE", "Maximum Consecutive Periods per Faculty"),
        ("SECTION_MAX_CONSECUTIVE", "Maximum Consecutive Periods per Section"),
        ("COURSE_MAX_PER_DAY", "Maximum Times a Course Appears per Day"),
        ("FIXED_ACTIVITY", "Fixed Day and Period for an Activity"),
        ("COURSE_PREFERRED_PERIODS", "Preferred Periods for a Course"),
        ("MINIMISE_SECTION_GAPS", "Minimise Section Gaps"),
        ("SPREAD_COURSES", "Spread Courses Across the Week"),
        ("BALANCE_DAILY_LOAD", "Balance Daily Load (Sections & Faculty)"),
        ("MINIMISE_ROOM_CHANGES", "Minimise Room Changes"),
        ("AVOID_REPEATED_LAST_PERIOD", "Avoid Repeated Last-Period Classes"),
    ]

    TARGET_TYPE_CHOICES = [
        ("GLOBAL", "All / Global"),
        ("FACULTY", "Specific Faculty"),
        ("SECTION", "Specific Section"),
        ("COURSE", "Specific Course"),
        ("ALLOCATION", "Specific Allocation"),
        ("ROOM", "Specific Room"),
    ]

    name = models.CharField(max_length=150)
    constraint_type = models.CharField(max_length=40, choices=CONSTRAINT_TYPE_CHOICES)
    target_type = models.CharField(max_length=20, choices=TARGET_TYPE_CHOICES, default="GLOBAL")
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE, null=True, blank=True)
    section = models.ForeignKey(Section, on_delete=models.CASCADE, null=True, blank=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, null=True, blank=True)
    allocation = models.ForeignKey(Allocation, on_delete=models.CASCADE, null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, null=True, blank=True)
    value = models.CharField(
        max_length=100,
        blank=True,
        help_text="Numeric limit (e.g. 18, 4, 2) or slot preference (e.g. MORNING, AFTERNOON, 1,2,3)",
    )
    is_hard = models.BooleanField(
        default=True, help_text="Hard constraints must be satisfied; soft constraints are optimised by weight."
    )
    weight = models.PositiveIntegerField(default=10, validators=[MinValueValidator(1)])
    enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ["-enabled", "-is_hard", "constraint_type", "name"]

    def clean(self):
        if self.target_type == "FACULTY" and not self.faculty_id:
            raise ValidationError({"faculty": "Select a faculty member for this target type."})
        if self.target_type == "SECTION" and not self.section_id:
            raise ValidationError({"section": "Select a section for this target type."})
        if self.target_type == "COURSE" and not self.course_id:
            raise ValidationError({"course": "Select a course for this target type."})
        if self.target_type == "ALLOCATION" and not self.allocation_id:
            raise ValidationError({"allocation": "Select an allocation for this target type."})
        if self.target_type == "ROOM" and not self.room_id:
            raise ValidationError({"room": "Select a room for this target type."})

        numeric_types = {
            "FACULTY_MAX_WEEKLY_LOAD",
            "FACULTY_MAX_DAILY_LOAD",
            "FACULTY_MAX_CONSECUTIVE",
            "SECTION_MAX_CONSECUTIVE",
            "COURSE_MAX_PER_DAY",
        }
        if self.constraint_type in numeric_types:
            if not self.value or not self.value.strip().isdigit() or int(self.value.strip()) < 1:
                raise ValidationError({"value": "Enter a positive integer value for this constraint."})

    @property
    def target_display(self):
        if self.target_type == "FACULTY" and self.faculty:
            return str(self.faculty)
        if self.target_type == "SECTION" and self.section:
            return str(self.section)
        if self.target_type == "COURSE" and self.course:
            return str(self.course)
        if self.target_type == "ALLOCATION" and self.allocation:
            return str(self.allocation)
        if self.target_type == "ROOM" and self.room:
            return str(self.room)
        return "All / Global"

    def __str__(self):
        mode = "Hard" if self.is_hard else f"Soft (w={self.weight})"
        return f"{self.name} [{self.get_constraint_type_display()} - {mode}]"
