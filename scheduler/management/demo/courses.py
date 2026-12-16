from scheduler.models import Course


def create_courses(sem3):
    courses = {}
    # Courses
    courses["CS301"], _ = Course.objects.get_or_create(
        code="CS301",
        defaults={
            "name": "Data Structures",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 1,
            "lab_hours": 0,
            "lab_block_length": 2,
            "required_room_type": "THEORY",
            "required_equipment": "projector",
        },
    )
    courses["CS301L"], _ = Course.objects.get_or_create(
        code="CS301L",
        defaults={
            "name": "Data Structures Lab",
            "semester": sem3,
            "theory_hours": 0,
            "tutorial_hours": 0,
            "lab_hours": 2,
            "lab_block_length": 2,
            "required_room_type": "LAB",
            "required_equipment": "computers",
        },
    )
    courses["CS302"], _ = Course.objects.get_or_create(
        code="CS302",
        defaults={
            "name": "Operating Systems",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 0,
            "lab_hours": 0,
            "lab_block_length": 2,
            "required_room_type": "THEORY",
            "required_equipment": "projector",
        },
    )
    courses["CS303"], _ = Course.objects.get_or_create(
        code="CS303",
        defaults={
            "name": "Database Systems",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 0,
            "lab_hours": 0,
            "lab_block_length": 2,
            "required_room_type": "THEORY",
            "required_equipment": "projector",
        },
    )
    courses["CS304"], _ = Course.objects.get_or_create(
        code="CS304",
        defaults={
            "name": "Discrete Mathematics",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 1,
            "lab_hours": 0,
            "lab_block_length": 2,
            "required_room_type": "SEMINAR",
            "required_equipment": "projector",
        },
    )
    courses["CS3E1"], _ = Course.objects.get_or_create(
        code="CS3E1",
        defaults={
            "name": "Machine Learning Basics",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 0,
            "lab_hours": 0,
            "elective_group": "ELEC-A",
            "required_room_type": "THEORY",
        },
    )
    courses["CS3E2"], _ = Course.objects.get_or_create(
        code="CS3E2",
        defaults={
            "name": "Cloud Computing Basics",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 0,
            "lab_hours": 0,
            "elective_group": "ELEC-A",
            "required_room_type": "THEORY",
        },
    )
    courses["EC301"], _ = Course.objects.get_or_create(
        code="EC301",
        defaults={
            "name": "Digital Logic Design",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 0,
            "lab_hours": 0,
            "required_room_type": "THEORY",
        },
    )
    courses["EC301L"], _ = Course.objects.get_or_create(
        code="EC301L",
        defaults={
            "name": "Digital Logic Lab",
            "semester": sem3,
            "theory_hours": 0,
            "tutorial_hours": 0,
            "lab_hours": 2,
            "lab_block_length": 2,
            "required_room_type": "LAB",
            "required_equipment": "oscilloscope",
        },
    )
    courses["EC302"], _ = Course.objects.get_or_create(
        code="EC302",
        defaults={
            "name": "Signals & Systems",
            "semester": sem3,
            "theory_hours": 3,
            "tutorial_hours": 1,
            "lab_hours": 0,
            "required_room_type": "THEORY",
        },
    )
    return courses
