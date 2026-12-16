from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Designation(models.Model):
    """Faculty designation with its strict weekly teaching-hour maximum."""

    name = models.CharField(max_length=100, unique=True)
    max_weekly_hours = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Designations"

    def __str__(self):
        return f"{self.name} (max {self.max_weekly_hours} hrs/week)"


class Faculty(models.Model):
    """Teaching staff member."""

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=20, unique=True)
    email = models.EmailField(blank=True)
    designation = models.ForeignKey(
        Designation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="faculty",
    )
    has_special_designation = models.BooleanField(
        default=False,
        help_text="Enable for roles such as HOD, Coordinator, or Dean.",
    )
    special_designation_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Enter the special role title when special designation is enabled.",
    )
    special_designation_max_weekly_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Required when special designation is enabled; overrides the designation maximum.",
    )
    courses = models.ManyToManyField(
        "Course",
        blank=True,
        related_name="qualified_faculty",
        help_text="Courses this faculty member can teach.",
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Faculty"

    def clean(self):
        if self.has_special_designation:
            errors = {}
            if not self.special_designation_name.strip():
                errors["special_designation_name"] = "Enter the special designation title."
            if not self.special_designation_max_weekly_hours:
                errors["special_designation_max_weekly_hours"] = (
                    "Enter a weekly maximum for the special designation."
                )
            if errors:
                raise ValidationError(errors)

    @property
    def weekly_max_hours(self):
        if self.has_special_designation:
            return self.special_designation_max_weekly_hours
        if self.designation_id:
            return self.designation.max_weekly_hours
        return None

    def __str__(self):
        return f"{self.name} ({self.code})"
