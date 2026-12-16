from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional

from ..models import Allocation, Course, Room, Section


@dataclass
class SessionUnit:
    """Represents a schedulable class unit (1-hr theory/tutorial or L-hr lab block)."""

    uid: str
    allocations: List[Allocation]
    course: Course
    faculty_id: int
    section_ids: List[int]
    batch_id: Optional[int]
    session_type: str  # THEORY, TUTORIAL, LAB
    duration: int
    required_capacity: int
    required_room_type: str
    required_equipment: set
    elective_group: str
    combined_group: str


def _get_matching_rooms(unit: SessionUnit, rooms: List[Room]) -> List[Room]:
    """Return eligible rooms for a SessionUnit, honoring dedicated section theory_room if set."""
    assigned_room_ids = {
        a.section.theory_room_id for a in unit.allocations if a.section.theory_room_id is not None
    }
    restrict_to_room_id = None
    if (
        unit.session_type != "LAB"
        and unit.required_room_type == "THEORY"
        and not unit.elective_group
        and len(assigned_room_ids) == 1
        and all(a.section.theory_room_id is not None for a in unit.allocations)
    ):
        restrict_to_room_id = next(iter(assigned_room_ids))

    return [
        r
        for r in rooms
        if (restrict_to_room_id is None or r.id == restrict_to_room_id)
        and r.room_type == unit.required_room_type
        and r.capacity >= unit.required_capacity
        and unit.required_equipment.issubset(r.equipment_set())
    ]


def build_session_units(sections: List[Section]) -> List[SessionUnit]:
    """Convert allocations for selected sections into schedulable SessionUnits."""
    section_ids = [s.id for s in sections]
    allocations = list(
        Allocation.objects.filter(section_id__in=section_ids)
        .select_related("faculty", "faculty__designation", "course", "section", "section__theory_room", "batch")
        .order_by("section_id", "course__code", "batch_id")
    )

    combined_groups: Dict[str, List[Allocation]] = defaultdict(list)
    regular_allocs: List[Allocation] = []

    for alloc in allocations:
        if alloc.combined_group.strip():
            combined_groups[alloc.combined_group.strip()].append(alloc)
        else:
            regular_allocs.append(alloc)

    units: List[SessionUnit] = []

    def _add_units_for_alloc_group(
        group_allocs: List[Allocation],
        combined_code: str = "",
        include_theory_tutorial: bool = True,
        include_lab: bool = True,
    ):
        rep = group_allocs[0]
        course = rep.course
        total_cap = sum(a.student_strength for a in group_allocs)
        sec_ids = [a.section_id for a in group_allocs]
        batch_id = rep.batch_id if len(group_allocs) == 1 else None
        req_eq = course.required_equipment_set()

        if include_theory_tutorial:
            for i in range(course.theory_hours):
                units.append(
                    SessionUnit(
                        uid=f"{'C_' + combined_code if combined_code else 'A_' + str(rep.id)}_T_{i}",
                        allocations=group_allocs,
                        course=course,
                        faculty_id=rep.faculty_id,
                        section_ids=sec_ids,
                        batch_id=batch_id,
                        session_type="THEORY",
                        duration=1,
                        required_capacity=total_cap,
                        required_room_type=course.required_room_type,
                        required_equipment=req_eq,
                        elective_group=course.elective_group.strip(),
                        combined_group=combined_code,
                    )
                )
            for i in range(course.tutorial_hours):
                units.append(
                    SessionUnit(
                        uid=f"{'C_' + combined_code if combined_code else 'A_' + str(rep.id)}_TU_{i}",
                        allocations=group_allocs,
                        course=course,
                        faculty_id=rep.faculty_id,
                        section_ids=sec_ids,
                        batch_id=batch_id,
                        session_type="TUTORIAL",
                        duration=1,
                        required_capacity=total_cap,
                        required_room_type=course.required_room_type,
                        required_equipment=req_eq,
                        elective_group=course.elective_group.strip(),
                        combined_group=combined_code,
                    )
                )
        if include_lab and course.lab_hours > 0:
            num_blocks = course.lab_hours // course.lab_block_length
            for i in range(num_blocks):
                units.append(
                    SessionUnit(
                        uid=f"{'C_' + combined_code if combined_code else 'A_' + str(rep.id)}_L_{i}",
                        allocations=group_allocs,
                        course=course,
                        faculty_id=rep.faculty_id,
                        section_ids=sec_ids,
                        batch_id=batch_id,
                        session_type="LAB",
                        duration=course.lab_block_length,
                        required_capacity=total_cap,
                        required_room_type="LAB",
                        required_equipment=req_eq,
                        elective_group=course.elective_group.strip(),
                        combined_group=combined_code,
                    )
                )

    batched_course_sections = {
        (alloc.course_id, alloc.section_id) for alloc in allocations if alloc.batch_id is not None
    }

    for alloc in regular_allocs:
        is_batch_lab = alloc.batch_id is not None
        _add_units_for_alloc_group(
            [alloc],
            include_theory_tutorial=not is_batch_lab,
            include_lab=is_batch_lab or (alloc.course_id, alloc.section_id) not in batched_course_sections,
        )

    for code, group_allocs in combined_groups.items():
        has_batch_lab_allocations = any(
            (alloc.course_id, alloc.section_id) in batched_course_sections for alloc in group_allocs
        )
        _add_units_for_alloc_group(
            group_allocs,
            combined_code=code,
            include_theory_tutorial=all(alloc.batch_id is None for alloc in group_allocs),
            include_lab=not has_batch_lab_allocations,
        )

    return units
