from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class WorkingDay(models.Model):
    """Day of the week configured as working or non-working."""

    DAY_CHOICES = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    name = models.CharField(max_length=20)
    day_order = models.PositiveSmallIntegerField(choices=DAY_CHOICES, unique=True)
    is_working = models.BooleanField(default=True)
    working_periods = models.ManyToManyField(
        "Period",
        blank=True,
        limit_choices_to={"is_break": False},
        related_name="working_days",
        help_text="Teaching periods active on this day. Leave all unchecked for a full day (all teaching periods).",
    )

    class Meta:
        ordering = ["day_order"]

    def get_allowed_period_numbers(self, teaching_periods) -> set:
        """Return set of allowed period_numbers for this day (all teaching periods if none explicitly selected)."""
        if not self.is_working:
            return set()
        selected = set(self.working_periods.filter(is_break=False).values_list("period_number", flat=True))
        return selected if selected else {p.period_number for p in teaching_periods}

    def __str__(self):
        status = "Working" if self.is_working else "Off"
        return f"{self.name} ({status})"


class Period(models.Model):
    """Time slot in a day, which may be a teaching period or a break."""

    period_number = models.PositiveIntegerField(unique=True, validators=[MinValueValidator(1)])
    label = models.CharField(max_length=40)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_break = models.BooleanField(default=False)

    class Meta:
        ordering = ["period_number"]

    def clean(self):
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be after start time."})

    def __str__(self):
        kind = "Break" if self.is_break else "Period"
        return f"{self.label} ({self.start_time.strftime('%H:%M')}-{self.end_time.strftime('%H:%M')}) [{kind}]"
