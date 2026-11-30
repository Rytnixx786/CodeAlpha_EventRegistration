from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.common.exceptions import DomainError
from apps.events.models import Event

from .models import Registration


def _queue_registration_email(user_email: str, event_title: str, reg_status: str, ticket_code: str):
    subject = f"Registration {reg_status.title()}: {event_title}"
    body = (
        f"Your registration for '{event_title}' is currently {reg_status}.\n"
        f"Ticket Code: {ticket_code}\n"
    )
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user_email],
        fail_silently=True,
    )


def register_for_event(*, user, event_id: int, notes: str = "") -> Registration:
    with transaction.atomic():
        try:
            event = Event.objects.select_for_update().get(pk=event_id, is_published=True)
        except Event.DoesNotExist as exc:
            raise DomainError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Event not found.") from exc

        now = timezone.now()
        if now >= event.start_at or now > event.registration_deadline:
            raise DomainError(
                status.HTTP_409_CONFLICT,
                "REGISTRATION_CLOSED",
                "Registration for this event is closed.",
            )

        if (
            Registration.objects.filter(user=user, event=event)
            .exclude(status=Registration.Status.CANCELLED)
            .exists()
        ):
            raise DomainError(
                status.HTTP_409_CONFLICT,
                "ALREADY_REGISTERED",
                "You already have an active registration for this event.",
            )

        confirmed_count = Registration.objects.filter(
            event=event, status=Registration.Status.CONFIRMED
        ).count()

        if confirmed_count < event.capacity:
            reg_status = Registration.Status.CONFIRMED
        elif settings.ENABLE_WAITLIST:
            reg_status = Registration.Status.WAITLISTED
        else:
            raise DomainError(
                status.HTTP_409_CONFLICT,
                "EVENT_FULL",
                "This event has reached maximum capacity.",
            )

        registration = Registration.objects.create(
            user=user,
            event=event,
            status=reg_status,
            notes=notes,
        )

        email = user.email
        title = event.title
        ticket = str(registration.ticket_code)
        transaction.on_commit(lambda: _queue_registration_email(email, title, reg_status, ticket))
        return registration


def cancel_registration(*, user, registration_id: int) -> Registration:
    with transaction.atomic():
        try:
            registration = Registration.objects.select_related("event").get(pk=registration_id)
        except Registration.DoesNotExist as exc:
            raise DomainError(
                status.HTTP_404_NOT_FOUND, "NOT_FOUND", "Registration not found."
            ) from exc

        if registration.user_id != user.id:
            raise DomainError(
                status.HTTP_403_FORBIDDEN,
                "PERMISSION_DENIED",
                "You can only cancel your own registration.",
            )

        event = Event.objects.select_for_update().get(pk=registration.event_id)

        if registration.status == Registration.Status.CANCELLED:
            raise DomainError(
                status.HTTP_409_CONFLICT,
                "ALREADY_CANCELLED",
                "This registration has already been cancelled.",
            )

        if timezone.now() >= event.start_at:
            raise DomainError(
                status.HTTP_409_CONFLICT,
                "EVENT_ALREADY_STARTED",
                "Registrations cannot be cancelled once the event has started.",
            )

        was_confirmed = registration.status == Registration.Status.CONFIRMED
        registration.status = Registration.Status.CANCELLED
        registration.cancelled_at = timezone.now()
        registration.save(update_fields=["status", "cancelled_at"])

        if was_confirmed:
            next_waitlisted = (
                Registration.objects.select_for_update()
                .select_related("user")
                .filter(event=event, status=Registration.Status.WAITLISTED)
                .order_by("registered_at", "id")
                .first()
            )
            if next_waitlisted:
                next_waitlisted.status = Registration.Status.CONFIRMED
                next_waitlisted.save(update_fields=["status"])
                promoted_email = next_waitlisted.user.email
                event_title = event.title
                promoted_ticket = str(next_waitlisted.ticket_code)
                transaction.on_commit(
                    lambda: _queue_registration_email(
                        promoted_email,
                        event_title,
                        Registration.Status.CONFIRMED,
                        promoted_ticket,
                    )
                )

        return registration
