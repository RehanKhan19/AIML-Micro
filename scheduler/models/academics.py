from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Semester(models.Model):
    """Academic semester or term."""

    name = models.CharField(max_length=80)
    number = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    academic_year = models.CharField(max_length=20, default="2026-27")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["number", "academic_year"]
        unique_together = ("number", "academic_year")

    def __str__(self):
        return f"{self.name} ({self.academic_year})"


class Section(models.Model):
    """Student section/class within a semester."""

    semester = models.ForeignKey(Semester, on_delete=models.CASCADE, related_name="sections")
    name = models.CharField(max_length=30)
    strength = models.PositiveIntegerField(default=60, validators=[MinValueValidator(1)])
    theory_room = models.ForeignKey(
        "Room",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_sections",
        help_text="Optional dedicated theory classroom for this section (e.g., CL01 for CSE A).",
    )

    class Meta:
        ordering = ["semester__number", "name"]
        unique_together = ("semester", "name")

    def clean(self):
        if self.theory_room_id and self.theory_room.room_type != "THEORY":
            raise ValidationError({"theory_room": f"Room {self.theory_room.code} is not a Theory Classroom."})

    def __str__(self):
        return f"Sem-{self.semester.number} {self.name}"


class Batch(models.Model):
    """Sub-group of a section for lab/tutorial sessions."""

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="batches")
    name = models.CharField(max_length=30)
    strength = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1)])

    class Meta:
        ordering = ["section", "name"]
        unique_together = ("section", "name")
        verbose_name_plural = "Batches"

    def clean(self):
        if self.section_id and self.strength > self.section.strength:
            raise ValidationError(
                {
                    "strength": f"Batch strength ({self.strength}) cannot exceed section strength ({self.section.strength})."
                }
            )

    def __str__(self):
        return f"{self.section} ({self.name})"
