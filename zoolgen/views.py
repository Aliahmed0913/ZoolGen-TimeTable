from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Schedule
from .serializers import GenerateScheduleSerializer, ScheduleSerializer
from .solvers.schedules import generate_schedule


class ScheduleListApiView(generics.ListAPIView):
    serializer_class = ScheduleSerializer

    def get_queryset(self):
        queryset = (
            Schedule.objects.select_related("course", "room", "time_slot__day")
            .prefetch_related("level", "instructor")
            .order_by("time_slot__day__name", "time_slot__start_time", "course__code")
        )

        instructor_id = self.request.query_params.get("instructor")
        day_id = self.request.query_params.get("day")
        level_id = self.request.query_params.get("level")

        if instructor_id:
            queryset = queryset.filter(instructor__id=instructor_id)
        if day_id:
            queryset = queryset.filter(time_slot__day__id=day_id)
        if level_id:
            queryset = queryset.filter(level__id=level_id)

        return queryset.distinct()


class GenerateScheduleApiView(APIView):
    def post(self, request):
        serializer = GenerateScheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = generate_schedule(rebuild=serializer.validated_data.get("rebuild", False))
        return Response(result, status=status.HTTP_201_CREATED)
