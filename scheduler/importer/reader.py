import csv
import io
from typing import List, Tuple

from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import Batch, Course, Faculty, Section, Semester
from .rows import ROW_HANDLERS
from .samples import SAMPLE_CSVS


def import_csv_data(entity_type: str, uploaded_file) -> Tuple[int, List[str]]:
    """
    Parse and import CSV rows for `entity_type`.
    Returns (created_or_updated_count, list_of_row_errors).
    """
    raw = uploaded_file.read().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    expected_headers = SAMPLE_CSVS[entity_type][0]
    if not reader.fieldnames:
        return 0, ["CSV file is empty or missing headers."]
    missing_cols = [h for h in expected_headers if h not in reader.fieldnames]
    if missing_cols:
        return 0, [f"Missing required CSV columns: {', '.join(missing_cols)}"]

    errors: List[str] = []
    success_count = 0

    with transaction.atomic():
        for row_num, row in enumerate(reader, start=2):
            try:
                obj = ROW_HANDLERS[entity_type](row)
                obj.full_clean()
                obj.save()
                success_count += 1
            except (
                Semester.DoesNotExist,
                Section.DoesNotExist,
                Batch.DoesNotExist,
                Faculty.DoesNotExist,
                Course.DoesNotExist,
                ValueError,
                ValidationError,
            ) as exc:
                errors.append(f"Row {row_num}: {exc}")

    return success_count, errors
