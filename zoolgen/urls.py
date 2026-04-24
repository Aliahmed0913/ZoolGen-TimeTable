from django.urls import path

from .views import GenerateScheduleApiView, ScheduleListApiView


urlpatterns = [
    path("api/schedules/generate/", GenerateScheduleApiView.as_view(), name="generate-schedule-api"),
    path("api/schedules/", ScheduleListApiView.as_view(), name="schedule-list-api"),
]
