from django import forms

from ..models import Course, Designation, Faculty
from .base import BootstrapFormMixin


class DesignationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Designation
        fields = ["name", "max_weekly_hours"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].help_text = "Type the designation title, for example Assistant Professor."
        self.fields["max_weekly_hours"].label = "Maximum Weekly Hours"
        self._apply_bootstrap()


class FacultyForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Faculty
        fields = [
            "code",
            "name",
            "email",
            "designation",
            "has_special_designation",
            "special_designation_name",
            "special_designation_max_weekly_hours",
            "courses",
        ]
        widgets = {
            "courses": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["courses"].queryset = Course.objects.order_by("code")
        self.fields["designation"].queryset = Designation.objects.order_by("name")
        self.fields["designation"].required = True
        self.fields["designation"].empty_label = "Select a designation"
        self.fields["designation"].help_text = "Create designations in Setup Data before assigning them."
        self.fields["has_special_designation"].label = "Has a special designation (HOD, Coordinator, Dean, etc.)"
        self.fields["special_designation_name"].label = "Special Designation"
        self.fields["special_designation_name"].help_text = "Type the role title, for example HOD or Coordinator."
        self.fields["special_designation_max_weekly_hours"].label = "Special Designation Maximum Weekly Hours"
        self.fields["special_designation_max_weekly_hours"].widget.attrs["min"] = 1
        self.fields["special_designation_name"].widget.attrs["maxlength"] = 100
        self._apply_bootstrap()

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("has_special_designation"):
            cleaned_data["special_designation_name"] = ""
            cleaned_data["special_designation_max_weekly_hours"] = None
        return cleaned_data
