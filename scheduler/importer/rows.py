from ..models import Allocation, Batch, Course, Faculty, Room, Section, Semester


def _parse_bool(val: str) -> bool:
    return (val or "").strip().lower() in ("1", "true", "yes", "y")


def import_semester(row):
    obj, _ = Semester.objects.update_or_create(
        number=int(row["number"].strip()),
        academic_year=row["academic_year"].strip(),
        defaults={
            "name": row["name"].strip(),
            "is_active": _parse_bool(row["is_active"]),
        },
    )
    return obj


def import_section(row):
    sem = Semester.objects.get(
        number=int(row["semester_number"].strip()),
        academic_year=row["academic_year"].strip(),
    )
    obj, _ = Section.objects.update_or_create(
        semester=sem,
        name=row["name"].strip(),
        defaults={"strength": int(row["strength"].strip())},
    )
    return obj


def import_batch(row):
    sem = Semester.objects.get(
        number=int(row["semester_number"].strip()),
        academic_year=row["academic_year"].strip(),
    )
    sec = Section.objects.get(semester=sem, name=row["section_name"].strip())
    obj, _ = Batch.objects.update_or_create(
        section=sec,
        name=row["name"].strip(),
        defaults={"strength": int(row["strength"].strip())},
    )
    return obj


def import_faculty(row):
    obj, _ = Faculty.objects.update_or_create(
        code=row["code"].strip(),
        defaults={
            "name": row["name"].strip(),
            "email": row["email"].strip(),
        },
    )
    return obj


def import_course(row):
    sem = Semester.objects.get(
        number=int(row["semester_number"].strip()),
        academic_year=row["academic_year"].strip(),
    )
    obj, _ = Course.objects.update_or_create(
        code=row["code"].strip(),
        defaults={
            "name": row["name"].strip(),
            "semester": sem,
            "theory_hours": int(row["theory_hours"].strip() or 0),
            "tutorial_hours": int(row["tutorial_hours"].strip() or 0),
            "lab_hours": int(row["lab_hours"].strip() or 0),
            "lab_block_length": int(row["lab_block_length"].strip() or 2),
            "elective_group": row["elective_group"].strip(),
            "required_room_type": row["required_room_type"].strip().upper() or "THEORY",
            "required_equipment": row["required_equipment"].strip(),
        },
    )
    return obj


def import_room(row):
    obj, _ = Room.objects.update_or_create(
        code=row["code"].strip(),
        defaults={
            "name": row["name"].strip(),
            "room_type": row["room_type"].strip().upper(),
            "capacity": int(row["capacity"].strip()),
            "equipment": row["equipment"].strip(),
            "building": row["building"].strip(),
        },
    )
    return obj


def import_allocation(row):
    fac = Faculty.objects.get(code=row["faculty_code"].strip())
    course = Course.objects.get(code=row["course_code"].strip())
    sem = Semester.objects.get(
        number=int(row["semester_number"].strip()),
        academic_year=row["academic_year"].strip(),
    )
    sec = Section.objects.get(semester=sem, name=row["section_name"].strip())
    b_name = row["batch_name"].strip()
    batch = Batch.objects.get(section=sec, name=b_name) if b_name else None
    obj, _ = Allocation.objects.update_or_create(
        faculty=fac,
        course=course,
        section=sec,
        batch=batch,
        defaults={"combined_group": row["combined_group"].strip()},
    )
    return obj


ROW_HANDLERS = {
    "semester": import_semester,
    "section": import_section,
    "batch": import_batch,
    "faculty": import_faculty,
    "course": import_course,
    "room": import_room,
    "allocation": import_allocation,
}
