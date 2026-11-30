import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q, UniqueConstraint


class Registration(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        WAITLISTED = "waitlisted", "Waitlisted"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="registrations",
    )
    event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="registrations",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    ticket_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    registered_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-registered_at"]
        indexes = [
            models.Index(fields=["event", "status", "registered_at"]),
            models.Index(fields=["user", "status"]),
        ]
        constraints = [
            UniqueConstraint(
                fields=["user", "event"],
                condition=~Q(status="cancelled"),
                name="one_active_registration_per_user_event",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user.email} -> {self.event.title} ({self.status})"
