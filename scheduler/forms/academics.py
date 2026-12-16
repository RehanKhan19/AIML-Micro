from django import forms

from ..models import Batch, Course, Room, Section, Semester
from .base import BootstrapFormMixin


class SemesterForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Semester
        fields = ["name", "number", "academic_year", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class SectionForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Section
        fields = ["semester", "name", "strength", "theory_room"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["theory_room"].queryset = Room.objects.filter(room_type="THEORY")
        self.fields["theory_room"].empty_label = "Any Theory Classroom (Auto)"
        self._apply_bootstrap()


class BatchForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Batch
        fields = ["section", "name", "strength"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class CourseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "code",
            "name",
            "semester",
            "theory_hours",
            "tutorial_hours",
            "lab_hours",
            "lab_block_length",
            "elective_group",
            "required_room_type",
            "required_equipment",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
