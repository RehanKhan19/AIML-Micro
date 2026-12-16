import io

import openpyxl
from django.core.management import call_command
from django.test import TestCase

from ..models import Section, Semester, Timetable
from ..solver import generate_timetable


class WebViewsAndImportExportTests(TestCase):
    def setUp(self):
        call_command("seed_demo")

    def test_login_required_redirects_anonymous(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_authenticated_pages_and_crud(self):
        logged_in = self.client.login(username="admin", password="admin123")
        self.assertTrue(logged_in)

        for url in [
            "/",
            "/data/workingday/",
            "/data/designation/",
            "/data/designation/add/",
            "/data/faculty/",
            "/data/faculty/add/",
            "/data/course/",
            "/constraints/",
            "/import/",
            "/generate/",
            "/timetables/",
        ]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, msg=f"Failed GET {url}")

        # Verify department CRUD is removed
        self.assertEqual(self.client.get("/data/department/").status_code, 404)

    def test_form_scripts_are_scoped_to_their_pages(self):
        self.client.login(username="admin", password="admin123")
        self.assertContains(self.client.get("/constraints/add/"), "js/scheduler/constraint-form.js")
        self.assertContains(self.client.get("/data/faculty/add/"), "js/scheduler/faculty-form.js")
        self.assertNotContains(self.client.get("/data/course/add/"), "js/scheduler/faculty-form.js")

    def test_timetable_controls_follow_generation_status(self):
        self.client.login(username="admin", password="admin123")
        tt = Timetable.objects.create(name="Status Test", semester=Semester.objects.first())
        url = f"/timetables/{tt.pk}/"
        for status in ("PENDING", "RUNNING", "COMPLETED", "FAILED", "INFEASIBLE"):
            with self.subTest(status=status):
                tt.generation_status = status
                tt.save(update_fields=["generation_status"])
                response = self.client.get(url)
                self.assertContains(response, "js/scheduler/timetable-detail.js", count=1)
                if status in ("PENDING", "RUNNING"):
                    self.assertContains(response, f'data-status-url="{url}status-api/"')
                else:
                    self.assertNotContains(response, "data-status-url")
                if status == "COMPLETED":
                    self.assertContains(response, 'id="timetable-target"')
                else:
                    self.assertNotContains(response, 'id="timetable-target"')

    def test_csv_sample_and_import_and_exports(self):
        self.client.login(username="admin", password="admin123")
        resp = self.client.get("/import/sample/semester/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("name,number,academic_year,is_active", resp.content.decode("utf-8"))

        # Generate a timetable and test Excel & PDF export (both sections and faculty)
        sem = Semester.objects.first()
        secs = list(Section.objects.all())
        tt = Timetable.objects.create(name="Export Test", semester=sem, time_limit_seconds=15)
        tt.sections.set(secs)
        generate_timetable(tt.id)
        tt.refresh_from_db()
        self.assertEqual(tt.generation_status, "COMPLETED")

        xlsx_resp = self.client.get(f"/timetables/{tt.id}/export/excel/")
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn("spreadsheetml", xlsx_resp["Content-Type"])
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_resp.content))
        self.assertIn("Sem3-A", wb.sheetnames)
        self.assertTrue(any(s.startswith("FAC-") for s in wb.sheetnames))

        pdf_resp = self.client.get(f"/timetables/{tt.id}/export/pdf/")
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp["Content-Type"], "application/pdf")
        self.assertTrue(pdf_resp.content.startswith(b"%PDF"))
