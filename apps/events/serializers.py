from rest_framework import serializers

from .models import Event


class EventSerializer(serializers.ModelSerializer):
    organizer_name = serializers.SerializerMethodField(read_only=True)
    seats_taken = serializers.IntegerField(read_only=True)
    seats_left = serializers.IntegerField(read_only=True)
    is_registration_open = serializers.BooleanField(read_only=True)

    class Meta:
        model = Event
        fields = (
            "id",
            "title",
            "slug",
            "description",
            "category",
            "venue",
            "is_online",
            "online_link",
            "start_at",
            "end_at",
            "registration_deadline",
            "capacity",
            "organizer",
            "organizer_name",
            "is_published",
            "banner_url",
            "seats_taken",
            "seats_left",
            "is_registration_open",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "slug",
            "organizer",
            "organizer_name",
            "seats_taken",
            "seats_left",
            "is_registration_open",
            "created_at",
            "updated_at",
        )

    def get_organizer_name(self, obj: Event) -> str:
        full_name = f"{obj.organizer.first_name} {obj.organizer.last_name}".strip()
        return full_name or obj.organizer.email

    def validate(self, attrs):
        start_at = attrs.get("start_at", getattr(self.instance, "start_at", None))
        end_at = attrs.get("end_at", getattr(self.instance, "end_at", None))
        deadline = attrs.get(
            "registration_deadline", getattr(self.instance, "registration_deadline", None)
        )
        capacity = attrs.get("capacity", getattr(self.instance, "capacity", None))

        if start_at and end_at and end_at <= start_at:
            raise serializers.ValidationError({"end_at": "end_at must be after start_at."})
        if start_at and deadline and deadline > start_at:
            raise serializers.ValidationError(
                {"registration_deadline": "registration_deadline must be on or before start_at."}
            )
        if capacity is not None and capacity <= 0:
            raise serializers.ValidationError({"capacity": "capacity must be greater than zero."})

        if self.instance and "capacity" in attrs:
            confirmed = self.instance.registrations.filter(status="confirmed").count()
            if attrs["capacity"] < confirmed:
                raise serializers.ValidationError(
                    {
                        "capacity": (
                            f"Cannot reduce capacity below current confirmed count ({confirmed})."
                        )
                    }
                )
        return attrs
