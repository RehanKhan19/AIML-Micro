from django import forms

from ..models import Period, Room, WorkingDay
from .base import BootstrapFormMixin


class RoomForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Room
        fields = ["code", "name", "room_type", "capacity", "equipment", "building"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class WorkingDayForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = WorkingDay
        fields = ["day_order", "name", "is_working", "working_periods"]
        widgets = {
            "working_periods": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["working_periods"].queryset = Period.objects.filter(is_break=False).order_by("period_number")
        self._apply_bootstrap()


class PeriodForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Period
        fields = ["period_number", "label", "start_time", "end_time", "is_break"]
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
