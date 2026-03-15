from django.contrib import admin
from .models import Instructor, Course, Day, Room, TimeSlot, Level, Schedule


# Register your models here.
@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ("title", "full_name")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("name",)
    filter_horizontal = ("instructor",)


@admin.register(Day)
class DayAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("name", "floor", "capacity")


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ("day", "start_time", "end_time")


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ("year", "section", "students")


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ("course", "level", "room", "time_slot")
