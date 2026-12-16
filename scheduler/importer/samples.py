import csv
import io
from typing import Dict, List, Tuple

SAMPLE_CSVS: Dict[str, Tuple[List[str], List[List[str]]]] = {
    "semester": (
        ["name", "number", "academic_year", "is_active"],
        [
            ["Odd Semester 3", "3", "2026-27", "true"],
            ["Odd Semester 5", "5", "2026-27", "true"],
        ],
    ),
    "section": (
        ["semester_number", "academic_year", "name", "strength"],
        [
            ["3", "2026-27", "A", "60"],
            ["3", "2026-27", "B", "60"],
        ],
    ),
    "batch": (
        ["semester_number", "academic_year", "section_name", "name", "strength"],
        [
            ["3", "2026-27", "A", "A1", "30"],
            ["3", "2026-27", "A", "A2", "30"],
        ],
    ),
    "faculty": (
        ["code", "name", "email"],
        [
            ["AT", "Dr. Alan Turing", "turing@college.edu"],
            ["GH", "Prof. Grace Hopper", "hopper@college.edu"],
        ],
    ),
    "course": (
        [
            "code",
            "name",
            "semester_number",
            "academic_year",
            "theory_hours",
            "tutorial_hours",
            "lab_hours",
            "lab_block_length",
            "elective_group",
            "required_room_type",
            "required_equipment",
        ],
        [
            ["CS301", "Data Structures", "3", "2026-27", "3", "1", "0", "2", "", "THEORY", "projector"],
            ["CS301L", "Data Structures Lab", "3", "2026-27", "0", "0", "2", "2", "", "LAB", "computers"],
        ],
    ),
    "room": (
        ["code", "name", "room_type", "capacity", "equipment", "building"],
        [
            ["LH-101", "Lecture Hall 101", "THEORY", "70", "projector,whiteboard", "Main Block"],
            ["CL-301", "Computer Lab 1", "LAB", "35", "computers,projector", "CS Block"],
        ],
    ),
    "allocation": (
        [
            "faculty_code",
            "course_code",
            "semester_number",
            "academic_year",
            "section_name",
            "batch_name",
            "combined_group",
        ],
        [
            ["AT", "CS301", "3", "2026-27", "A", "", ""],
            ["AT", "CS301L", "3", "2026-27", "A", "A1", ""],
        ],
    ),
}


def generate_sample_csv(entity_type: str) -> str:
    """Return CSV string with header and sample rows for the given entity type."""
    headers, rows = SAMPLE_CSVS[entity_type]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue()
