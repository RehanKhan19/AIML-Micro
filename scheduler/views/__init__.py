from .registry import CRUD_REGISTRY
from .dashboard import dashboard
from .crud import crud_list, crud_create, crud_edit, crud_delete
from .constraints import constraint_list, constraint_create, constraint_edit, constraint_toggle, constraint_delete
from .generation import generate_timetable_view, timetable_status_api
from .timetables import (
    timetable_list,
    timetable_set_status,
    timetable_delete,
    timetable_detail,
    timetable_entry_edit,
)
from .transfers import csv_import_view, csv_sample_download, export_excel_view, export_pdf_view

__all__ = [
    "CRUD_REGISTRY",
    "dashboard",
    "crud_list",
    "crud_create",
    "crud_edit",
    "crud_delete",
    "constraint_list",
    "constraint_create",
    "constraint_edit",
    "constraint_toggle",
    "constraint_delete",
    "generate_timetable_view",
    "timetable_status_api",
    "timetable_list",
    "timetable_set_status",
    "timetable_delete",
    "timetable_detail",
    "timetable_entry_edit",
    "csv_import_view",
    "csv_sample_download",
    "export_excel_view",
    "export_pdf_view",
]
