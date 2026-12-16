from io import BytesIO

from django.core.management import call_command
from django.test import TestCase

from ..importer import SAMPLE_CSVS, generate_sample_csv, import_csv_data
from ..models import Semester


class CSVImportTests(TestCase):
    def test_sample_files_can_be_imported_twice(self):
        call_command("seed_demo")
        for entity, (_, rows) in SAMPLE_CSVS.items():
            with self.subTest(entity=entity):
                sample = generate_sample_csv(entity).encode()
                for _ in range(2):
                    self.assertEqual(import_csv_data(entity, BytesIO(sample)), (len(rows), []))

    def test_invalid_row_keeps_its_line_number_and_valid_rows_are_saved(self):
        upload = BytesIO(
            b"name,number,academic_year,is_active\nInvalid,abc,2026-27,true\nSemester 3,3,2026-27,true\n"
        )
        count, errors = import_csv_data("semester", upload)
        self.assertEqual(count, 1)
        self.assertEqual(len(errors), 1)
        self.assertIn("Row 2:", errors[0])
        self.assertEqual(Semester.objects.get().number, 3)
