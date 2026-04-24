from django.db import models


class Instructor(models.Model):
    class TeacherTitle(models.TextChoices):
        MR = "Mr.", "Mr."
        MS = "Ms.", "Ms."
        DR = "Dr.", "Dr."

    title = models.CharField(max_length=10, choices=TeacherTitle.choices)
    full_name = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.title} {self.full_name}"


class Department(models.Model):
    class DepartmentName(models.TextChoices):
        SCIENCE = "Science", "Science"
        ARTS = "Arts", "Arts"
        COMMERCE = "Commerce", "Commerce"
        ENGINEERING = "Engineering", "Engineering"
        MEDICINE = "Medicine", "Medicine"

    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    instructor = models.ManyToManyField(
        "Instructor", blank=True, related_name="courses"
    )
    year = models.PositiveIntegerField(null=True, blank=True)
    department = models.ForeignKey(
        "Department",
        on_delete=models.CASCADE,
        related_name="courses",
        null=True,
        blank=True,
    )
    lab_sessions_per_week = models.PositiveIntegerField(default=1)
    lecture_sessions_per_week = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.code} - {self.name}"


class Day(models.Model):
    class DayOfWeek(models.TextChoices):
        SUTERDAY = "Saturday", "Saturday"
        SUNDAY = "Sunday", "Sunday"
        MONDAY = "Monday", "Monday"
        TUESDAY = "Tuesday", "Tuesday"
        WEDNESDAY = "Wednesday", "Wednesday"
        THURSDAY = "Thursday", "Thursday"

    name = models.CharField(max_length=20, choices=DayOfWeek.choices, unique=True)

    def __str__(self):
        return self.name


class Room(models.Model):
    class RoomType(models.TextChoices):
        LECTURE_HALL = "Lecture_Hall", "Lecture Hall"
        LABORATORY = "Laboratory", "Laboratory"

    name = models.CharField(max_length=100, unique=True)
    floor = models.PositiveIntegerField()
    capacity = models.PositiveIntegerField()
    room_type = models.CharField(
        max_length=20,
        choices=RoomType.choices,
    )

    def __str__(self):
        return f"{self.name} (Floor {self.floor}, Capacity {self.capacity}, Type {self.room_type})"


class TimeSlot(models.Model):
    day = models.ForeignKey("Day", on_delete=models.CASCADE, related_name="time_slots")
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["day", "start_time", "end_time"],
                name="unique_day_time_range",
            )
        ]

    def __str__(self):
        return f"{self.day} {self.start_time} - {self.end_time}"


class Level(models.Model):
    year = models.PositiveIntegerField()
    section = models.CharField(max_length=10)
    students = models.PositiveIntegerField()
    department = models.ForeignKey(
        "Department",
        on_delete=models.CASCADE,
        related_name="levels",
        null=True,
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["year", "section"], name="unique_section_per_year"
            )
        ]

    def __str__(self):
        return f"Year {self.year} - {self.section}"


class Schedule(models.Model):
    # One scheduled class for per student section.
    class TypeOfSession(models.TextChoices):
        LECTURE = "Lecture", "Lecture"
        LAB = "Lab", "Lab"

    session_type = models.CharField(max_length=10, choices=TypeOfSession.choices)
    course = models.ForeignKey(
        "Course", on_delete=models.CASCADE, related_name="schedules"
    )
    level = models.ManyToManyField(
        "Level",
        related_name="schedules",
        blank=True,
    )
    room = models.ForeignKey(
        "Room",
        on_delete=models.CASCADE,
        related_name="schedules",
        blank=True,
        null=True,
    )
    time_slot = models.ForeignKey(
        "TimeSlot",
        on_delete=models.CASCADE,
        related_name="schedules",
        blank=True,
        null=True,
    )
    instructor = models.ManyToManyField(
        "Instructor",
        related_name="schedules",
        blank=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["room", "time_slot"], name="unique_room_per_time_slot"
            ),
            models.UniqueConstraint(
                fields=["room", "time_slot", "course"],
                name="unique_room_per_time_slot_and_course",
            ),
        ]

    def __str__(self):
        return f"{self.course} for {self.level} in {self.room} at {self.time_slot}"
