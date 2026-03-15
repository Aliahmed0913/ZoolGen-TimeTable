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


class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    instructor = models.ManyToManyField(
        "Instructor", blank=True, related_name="courses"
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
    name = models.CharField(max_length=100, unique=True)
    floor = models.PositiveIntegerField()
    capacity = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.name} (Floor {self.floor}, Capacity {self.capacity})"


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
    courses = models.ManyToManyField("Course", blank=True, related_name="levels")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["year", "section"], name="unique_section_per_year"
            )
        ]

    def __str__(self):
        return f"Year {self.year} - {self.section}"


class Schedule(models.Model):
    # One scheduled class for one student group.
    course = models.ForeignKey(
        "Course", on_delete=models.CASCADE, related_name="schedules"
    )
    level = models.ForeignKey(
        "Level", on_delete=models.CASCADE, related_name="schedules"
    )
    room = models.ForeignKey("Room", on_delete=models.CASCADE, related_name="schedules")
    time_slot = models.ForeignKey(
        "TimeSlot", on_delete=models.CASCADE, related_name="schedules"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["room", "time_slot"], name="unique_room_per_time_slot"
            ),
            models.UniqueConstraint(
                fields=["level", "time_slot"],
                name="unique_level_per_time_slot",
            ),
            models.UniqueConstraint(
                fields=["course", "level", "time_slot"],
                name="unique_course_level_time_slot",
            ),
        ]

    def __str__(self):
        return f"{self.course} for {self.level} in {self.room} at {self.time_slot}"
