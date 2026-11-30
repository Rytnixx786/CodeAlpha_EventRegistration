from rest_framework import serializers

from .models import Registration


class RegistrationCreateSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class RegistrationSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    user_name = serializers.SerializerMethodField(read_only=True)
    event_title = serializers.CharField(source="event.title", read_only=True)
    event_start_at = serializers.DateTimeField(source="event.start_at", read_only=True)

    class Meta:
        model = Registration
        fields = (
            "id",
            "event",
            "event_title",
            "event_start_at",
            "user",
            "user_email",
            "user_name",
            "status",
            "ticket_code",
            "registered_at",
            "cancelled_at",
            "notes",
        )
        read_only_fields = fields

    def get_user_name(self, obj: Registration) -> str:
        full_name = f"{obj.user.first_name} {obj.user.last_name}".strip()
        return full_name or obj.user.email
