from collections import defaultdict

from django.db import transaction
from django.db.models import Q

from ..models import Course, Instructor, Level, Room, Schedule, TimeSlot

COMBINE_SECTIONS_LAB_CAPACITY = 10
# line 35 add Room type filter instead to work with labs only for the max capacity
DAY_ORDER = {
    "Saturday": 0,
    "Sunday": 1,
    "Monday": 2,
    "Tuesday": 3,
    "Wednesday": 4,
    "Thursday": 5,
}


def generate_schedule(rebuild=False):
    """
    Create schedule shells first, then assign lecture and lab sessions.

    - Lectures are created once per year/course and include all sections in that year.
    - Labs are created per section pair when a room can handle the combined capacity,
      otherwise each section gets its own lab session.
    """
    if Schedule.objects.exists():
        if not rebuild:
            return {
                "created": 0,
                "lecture_assigned": 0,
                "lab_assigned": 0,
                "skipped": "Schedule rows already exist. Call with rebuild=True to regenerate.",
            }
        Schedule.objects.all().delete()
    # Get the largest lab room capacities to guide how sections can be combined into the same lab session.
    largest_labs_capacity = (
        list(
            Room.objects.filter(room_type=Room.RoomType.LABORATORY)
            .order_by("-capacity")
            .values_list("capacity", flat=True)
            .distinct()
        )[:COMBINE_SECTIONS_LAB_CAPACITY]
        or []
    )

    with transaction.atomic():
        _create_lecture_shells()
        _create_lab_shells(largest_labs_capacity)
        lecture_assigned = assign_rooms_and_timeslots_to_lectures()
        lab_assigned = assign_rooms_and_timeslots_to_labs()

    return {
        "created": Schedule.objects.count(),
        "lecture_assigned": lecture_assigned,
        "lab_assigned": lab_assigned,
    }


def _create_lecture_shells():
    # Group by department + year so sections from different departments are never mixed.
    levels = Level.objects.select_related("department").order_by("year", "section")
    levels_by_year = defaultdict(list)
    for level in levels:
        levels_by_year[(level.department_id, level.year)].append(level)

    for (_, year), year_levels in levels_by_year.items():
        if not year_levels:
            continue
        courses = _courses_for_group(year_levels[0].department, year)
        for course in courses:
            for _ in range(course.lecture_sessions_per_week):
                schedule = Schedule.objects.create(
                    course=course,
                    session_type=Schedule.TypeOfSession.LECTURE,
                )
                schedule.level.set(year_levels)


def _create_lab_shells(max_room_capacity):
    levels = Level.objects.select_related("department").order_by("year", "section")
    levels_by_year = defaultdict(list)
    for level in levels:
        levels_by_year[(level.department_id, level.year)].append(level)

    for (_, year), year_levels in levels_by_year.items():
        if not year_levels:
            continue

        courses = _courses_for_group(year_levels[0].department, year)
        for course in courses:
            grouped_sections = _lab_sections(year_levels, max_room_capacity)
            for _ in range(course.lab_sessions_per_week):
                for section_group in grouped_sections:
                    schedule = Schedule.objects.create(
                        course=course,
                        session_type=Schedule.TypeOfSession.LAB,
                    )
                    schedule.level.set(section_group)


def _courses_for_group(department, year):
    # If a course has a specific year, keep it inside that year only.
    queryset = Course.objects.all()
    if department_id := getattr(department, "id", None):
        queryset = queryset.filter(department_id=department_id)
    else:
        queryset = queryset.filter(department__isnull=True)
    return queryset.filter(Q(year=year) | Q(year__isnull=True))


def _lab_sections(levels, max_rooms_capacity):
    """combine adjacent sections into the same lab session when possible based on room capacity"""
    ordered_levels = sorted(levels, key=lambda level: (level.section))
    groups = []
    level_index = 0
    room_index = 0
    if not max_rooms_capacity:
        return [[level] for level in ordered_levels]
    # check if there two adjacent sections can fit on the same lab session class
    while level_index < len(ordered_levels):
        current = ordered_levels[level_index]
        if level_index + 1 < len(ordered_levels):
            nxt = ordered_levels[level_index + 1]
            fit_size_room = max_rooms_capacity[room_index]
            if current.students + nxt.students <= fit_size_room:
                groups.append([current, nxt])
                level_index += 2
                continue
            elif room_index + 1 < len(max_rooms_capacity):
                room_index += 1
                continue

        groups.append([current])
        level_index += 1

    return groups


def assign_rooms_and_timeslots_to_lectures():
    """
    Assign lecture sessions with an early-slot preference and best-fit room choice.
    A lecture uses all sections of the same year, so it needs a large enough room.
    """
    schedules = list(
        Schedule.objects.filter(
            session_type=Schedule.TypeOfSession.LECTURE,
            room__isnull=True,
            time_slot__isnull=True,
        )
        .select_related("course")
        .prefetch_related("level", "course__instructor")
    )
    return _assign_schedules(schedules, prefer_early=True)


def assign_rooms_and_timeslots_to_labs():
    """
    Assign lab sessions after lectures.
    Labs use the remaining availability and may attach more than one teacher when
    multiple sections are combined into the same lab session.
    """
    schedules = list(
        Schedule.objects.filter(
            session_type=Schedule.TypeOfSession.LAB,
            room__isnull=True,
            time_slot__isnull=True,
        )
        .select_related("course")
        .prefetch_related("level", "course__instructor")
    )
    return _assign_schedules(schedules, prefer_early=False)


def _assign_schedules(schedules, prefer_early):
    if not schedules:
        return 0

    time_slots = _get_ordered_time_slots(early_first=prefer_early)
    rooms = list(Room.objects.order_by("capacity", "name"))
    room_busy, level_busy, instructor_busy, instructor_load = _build_busy_maps()
    assigned_count = 0

    schedule_meta = {}
    for schedule in schedules:
        levels = list(schedule.level.all())
        schedule_meta[schedule.id] = {
            "levels": levels,
            "level_ids": [level.id for level in levels],
            "student_count": sum(level.students for level in levels),
            "level_count": len(levels),
            "course_instructors": list(schedule.course.instructor.all()),
        }

    # Larger sessions first reduces dead ends if they have fewer room choices.
    schedules.sort(
        key=lambda schedule: (
            -schedule_meta[schedule.id]["level_count"],
            -schedule_meta[schedule.id]["student_count"],
            schedule.course_id,
            schedule.id,
        )
    )

    for schedule in schedules:
        metadata = schedule_meta[schedule.id]
        required_capacity = metadata["student_count"]
        if schedule.session_type == Schedule.TypeOfSession.LECTURE:
            required_room_type = Room.RoomType.LECTURE_HALL
        else:
            required_room_type = Room.RoomType.LABORATORY
        candidate_rooms = [
            room
            for room in rooms
            if room.capacity >= required_capacity
            and room.room_type == required_room_type
        ]
        candidate_slots = time_slots

        placed = False
        for time_slot in candidate_slots:
            if _levels_conflict(metadata["level_ids"], time_slot.id, level_busy):
                continue

            instructors = _choose_instructors(
                schedule=schedule,
                course_instructors=metadata["course_instructors"],
                time_slot_id=time_slot.id,
                instructor_busy=instructor_busy,
                instructor_load=instructor_load,
            )
            if not instructors:
                continue

            for room in candidate_rooms:
                if room.id in room_busy[time_slot.id]:
                    continue

                schedule.room = room
                schedule.time_slot = time_slot
                schedule.save(update_fields=["room", "time_slot"])
                schedule.instructor.set(instructors)

                room_busy[time_slot.id].add(room.id)
                for level_id in metadata["level_ids"]:
                    level_busy[time_slot.id].add(level_id)
                for instructor in instructors:
                    instructor_busy[time_slot.id].add(instructor.id)
                    instructor_load[instructor.id] += 1

                assigned_count += 1
                placed = True
                break

            if placed:
                break

    return assigned_count


def _get_ordered_time_slots(early_first=True):
    """fetch time slots and order by day and time on ascending if early_first,
    otherwise on descending"""
    slots = list(TimeSlot.objects.select_related("day").all())
    slots.sort(
        key=lambda slot: (
            DAY_ORDER.get(slot.day.name, 99),
            _time_sort_value(slot, early_first),
        )
    )
    return slots


def _time_sort_value(slot, early_first):
    total_minutes = (slot.start_time.hour * 60) + slot.start_time.minute
    return total_minutes if early_first else -total_minutes


def _build_busy_maps():
    """Based on time slots already assigned to schedules,
    build maps of room, level, and instructor busy times,
    and a map of instructor load for better balancing."""
    room_busy = defaultdict(set)
    level_busy = defaultdict(set)
    instructor_busy = defaultdict(set)
    instructor_load = defaultdict(int)

    scheduled_rows = Schedule.objects.filter(
        room__isnull=False, time_slot__isnull=False
    ).prefetch_related("level", "instructor")
    for schedule in scheduled_rows:
        slot_id = schedule.time_slot_id
        room_busy[slot_id].add(schedule.room_id)
        for level_id in schedule.level.values_list("id", flat=True):
            level_busy[slot_id].add(level_id)
        for instructor_id in schedule.instructor.values_list("id", flat=True):
            instructor_busy[slot_id].add(instructor_id)
            instructor_load[instructor_id] += 1

    return room_busy, level_busy, instructor_busy, instructor_load


def _levels_conflict(level_ids, time_slot_id, level_busy):
    # Check if any of the levels in the schedule are already busy at the given time slot.
    return any(level_id in level_busy[time_slot_id] for level_id in level_ids)


def _choose_instructors(
    schedule,
    course_instructors,
    time_slot_id,
    instructor_busy,
    instructor_load,
):
    available = [
        instructor
        for instructor in course_instructors
        if instructor.id not in instructor_busy[time_slot_id]
    ]
    if not available:
        return []

    if schedule.session_type == Schedule.TypeOfSession.LECTURE:
        lecture_teachers = [
            available_teacher
            for available_teacher in available
            if available_teacher.title == Instructor.TeacherTitle.DR
        ]
        return lecture_teachers or [available[0]]

    # Lighter loaded teachers are used first to spread work across the course team.
    available.sort(
        key=lambda instructor: (instructor_load[instructor.id], instructor.id)
    )
    lab_teachers = [
        available_teacher
        for available_teacher in available
        if available_teacher.title != Instructor.TeacherTitle.DR
    ]
    if lab_teachers:
        return [lab_teachers[0]]
    return [available[0]]
