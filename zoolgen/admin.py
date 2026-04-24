from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import path, reverse

from .models import Course, Day, Department, Instructor, Level, Room, Schedule, TimeSlot
from .solvers.schedules import generate_schedule


@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ("title", "full_name")
    search_fields = ("full_name",)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "department",
        "year",
        "lecture_sessions_per_week",
        "lab_sessions_per_week",
    )
    list_filter = ("department", "year")
    search_fields = ("name", "code")
    filter_horizontal = ("instructor",)


@admin.register(Day)
class DayAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("name", "room_type", "floor", "capacity")
    list_filter = ("room_type",)
    search_fields = ("name",)


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ("day", "start_time", "end_time")
    list_filter = ("day",)


@admin.register(Level)
class LevelAdmin(admin.ModelAdmin):
    list_display = ("year", "section", "department", "students")
    list_filter = ("department", "year")


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    change_list_template = "admin/zoolgen/schedule/change_list.html"
    list_display = ("course", "session_type", "room", "time_slot", "levels_display", "instructors_display")
    list_filter = ("session_type", "room__room_type", "time_slot__day", "course__department")
    search_fields = ("course__name", "course__code")
    filter_horizontal = ("level", "instructor")
    readonly_fields = ("levels_display", "instructors_display")

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "generate/",
                self.admin_site.admin_view(self.generate_schedule_view),
                name="zoolgen_schedule_generate",
            ),
        ]
        return custom_urls + urls

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["generate_schedule_url"] = reverse(
            "admin:zoolgen_schedule_generate"
        )
        return super().changelist_view(request, extra_context=extra_context)

    def generate_schedule_view(self, request):
        if request.method == "POST":
            try:
                rebuild = request.POST.get("rebuild") == "on"
                result = generate_schedule(rebuild=rebuild)
                self.message_user(
                    request,
                    (
                        f"Schedule generation finished. "
                        f"Created: {result['created']}, "
                        f"lectures assigned: {result['lecture_assigned']}, "
                        f"labs assigned: {result['lab_assigned']}."
                    ),
                    level=messages.SUCCESS,
                )
            except Exception as exc:
                self.message_user(
                    request,
                    f"Schedule generation failed: {exc}",
                    level=messages.ERROR,
                )
            return HttpResponseRedirect(reverse("admin:zoolgen_schedule_changelist"))

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": "Generate schedule",
        }
        return TemplateResponse(
            request,
            "admin/zoolgen/schedule/generate_schedule.html",
            context,
        )

    @admin.display(description="Levels")
    def levels_display(self, obj):
        return ", ".join(
            f"Y{level.year}-{level.section}" for level in obj.level.all()
        ) or "-"

    @admin.display(description="Instructors")
    def instructors_display(self, obj):
        return ", ".join(instructor.full_name for instructor in obj.instructor.all()) or "-"
