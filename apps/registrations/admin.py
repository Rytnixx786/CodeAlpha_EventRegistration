from django.contrib import admin

from .models import Registration


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("user", "event", "status", "ticket_code", "registered_at", "cancelled_at")
    list_filter = ("status", "registered_at", "event__category")
    search_fields = ("user__email", "event__title", "ticket_code")
    readonly_fields = ("ticket_code", "registered_at", "cancelled_at")
