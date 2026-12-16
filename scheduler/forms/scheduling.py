from django import forms

from ..models import Allocation, Constraint, FixedActivity, Unavailability
from .base import BootstrapFormMixin


class AllocationForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Allocation
        fields = ["faculty", "course", "section", "batch", "combined_group"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["batch"].label = "Batch (labs only)"
        self.fields["batch"].empty_label = "Whole section (all batches together)"
        self._apply_bootstrap()


class UnavailabilityForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Unavailability
        fields = ["target_type", "faculty", "room", "section", "day", "period", "reason"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class FixedActivityForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = FixedActivity
        fields = ["allocation", "day", "period", "room", "notes"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class ConstraintForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Constraint
        fields = [
            "name",
            "constraint_type",
            "target_type",
            "faculty",
            "section",
            "course",
            "allocation",
            "room",
            "value",
            "is_hard",
            "weight",
            "enabled",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
