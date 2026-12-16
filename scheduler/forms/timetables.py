from django import forms

from ..models import Period, Section, Semester, TimetableEntry, WorkingDay
from .base import BootstrapFormMixin


class TimetableGenerateForm(BootstrapFormMixin, forms.Form):
    name = forms.CharField(max_length=120, initial="Generated Timetable")
    semester = forms.ModelChoiceField(queryset=Semester.objects.all())
    sections = forms.ModelMultipleChoiceField(
        queryset=Section.objects.select_related("semester").all(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
    )
    time_limit_seconds = forms.IntegerField(min_value=5, max_value=300, initial=30)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name == "sections":
                field.widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class TimetableEntryEditForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TimetableEntry
        fields = ["day", "period", "room", "is_locked"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["day"].queryset = WorkingDay.objects.filter(is_working=True)
        self.fields["period"].queryset = Period.objects.filter(is_break=False)
        self._apply_bootstrap()


class CSVImportForm(BootstrapFormMixin, forms.Form):
    ENTITY_CHOICES = [
        ("semester", "Semesters"),
        ("section", "Sections"),
        ("batch", "Batches"),
        ("faculty", "Faculty"),
        ("course", "Courses"),
        ("room", "Rooms"),
        ("allocation", "Allocations"),
    ]

    entity_type = forms.ChoiceField(choices=ENTITY_CHOICES)
    csv_file = forms.FileField(help_text="Upload a UTF-8 CSV file matching the sample header format.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
