from django.contrib import admin

from apps.registrations.models import Registration

from .models import Event


class RegistrationInline(admin.TabularInline):
    model = Registration
    extra = 0
    readonly_fields = ("ticket_code", "registered_at", "cancelled_at")
    autocomplete_fields = ("user",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "organizer",
        "start_at",
        "capacity",
        "seats_left_display",
        "is_published",
    )
    list_filter = ("category", "is_published", "is_online", "start_at")
    search_fields = ("title", "description", "venue", "organizer__email")
    readonly_fields = ("slug", "seats_left_display", "created_at", "updated_at")
    inlines = [RegistrationInline]

    @admin.display(description="Seats Left")
    def seats_left_display(self, obj: Event) -> int:
        return obj.seats_left
