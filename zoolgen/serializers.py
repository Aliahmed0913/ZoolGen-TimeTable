from rest_framework import serializers

from .models import Schedule


class ScheduleCourseSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    code = serializers.CharField()
    name = serializers.CharField()


class ScheduleRoomSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    room_type = serializers.CharField()


class ScheduleTimeSlotSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    day = serializers.CharField(source="day.name")
    start_time = serializers.SerializerMethodField()
    end_time = serializers.SerializerMethodField()

    def get_start_time(self, obj):
        return obj.start_time.strftime("%I:%M %p")

    def get_end_time(self, obj):
        return obj.end_time.strftime("%I:%M %p")


class ScheduleLevelSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    year = serializers.IntegerField()
    section = serializers.CharField()


class ScheduleInstructorSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    full_name = serializers.CharField()


class ScheduleSerializer(serializers.ModelSerializer):
    course = ScheduleCourseSerializer(read_only=True)
    room = ScheduleRoomSerializer(read_only=True)
    time_slot = ScheduleTimeSlotSerializer(read_only=True)
    levels = ScheduleLevelSerializer(source="level", many=True, read_only=True)
    instructors = ScheduleInstructorSerializer(source="instructor", many=True, read_only=True)

    class Meta:
        model = Schedule
        fields = (
            "id",
            "session_type",
            "course",
            "room",
            "time_slot",
            "levels",
            "instructors",
        )


class GenerateScheduleSerializer(serializers.Serializer):
    rebuild = serializers.BooleanField(default=False, required=False)
