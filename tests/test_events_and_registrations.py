from datetime import timedelta

import pytest
from django.core import mail
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import Event
from apps.registrations.models import Registration

from .factories import EventFactory, OrganizerFactory, RegistrationFactory, UserFactory

pytestmark = pytest.mark.django_db


class TestAuthAndHealth:
    def test_health_and_openapi_docs(self, api_client):
        res = api_client.get("/api/health/")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "database": "ok"}

        schema = api_client.get("/api/schema/")
        assert schema.status_code == 200
        docs = api_client.get("/api/docs/")
        assert docs.status_code == 200

    def test_register_login_refresh_and_me_flow(self, api_client):
        reg = api_client.post(
            "/api/auth/register/",
            {
                "email": "Alice@Example.com",
                "password": "StrongPassword123!",
                "first_name": "Alice",
                "last_name": "Rahman",
                "role": "organizer",
            },
            format="json",
        )
        assert reg.status_code == 201
        assert reg.json()["email"] == "alice@example.com"
        assert reg.json()["role"] == "organizer"

        dup = api_client.post(
            "/api/auth/register/",
            {"email": "alice@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        assert dup.status_code == 400
        assert dup.json()["error"]["code"] == "VALIDATION_ERROR"

        login = api_client.post(
            "/api/auth/login/",
            {"email": "alice@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        assert login.status_code == 200
        tokens = login.json()
        assert "access" in tokens and "refresh" in tokens

        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        me = api_client.get("/api/auth/me/")
        assert me.status_code == 200
        assert me.json()["email"] == "alice@example.com"

        refreshed = api_client.post(
            "/api/auth/refresh/",
            {"refresh": tokens["refresh"]},
            format="json",
        )
        assert refreshed.status_code == 200
        assert "access" in refreshed.json()


class TestModelConstraints:
    def test_event_date_and_capacity_constraints(self):
        organizer = OrganizerFactory()
        now = timezone.now()

        with pytest.raises(IntegrityError), transaction.atomic():
            Event.objects.create(
                title="Bad Dates",
                description="desc",
                category=Event.Category.TECH,
                venue="Room A",
                start_at=now + timedelta(days=5),
                end_at=now + timedelta(days=4),
                registration_deadline=now + timedelta(days=3),
                capacity=10,
                organizer=organizer,
            )

        with pytest.raises(IntegrityError), transaction.atomic():
            Event.objects.create(
                title="Late Deadline",
                description="desc",
                category=Event.Category.TECH,
                venue="Room A",
                start_at=now + timedelta(days=5),
                end_at=now + timedelta(days=6),
                registration_deadline=now + timedelta(days=6),
                capacity=10,
                organizer=organizer,
            )

    def test_partial_unique_active_registration_constraint(self):
        user = UserFactory()
        event = EventFactory()
        first = RegistrationFactory(user=user, event=event, status=Registration.Status.CONFIRMED)

        with pytest.raises(IntegrityError), transaction.atomic():
            Registration.objects.create(
                user=user,
                event=event,
                status=Registration.Status.WAITLISTED,
            )

        first.status = Registration.Status.CANCELLED
        first.save()
        re_reg = Registration.objects.create(
            user=user,
            event=event,
            status=Registration.Status.CONFIRMED,
        )
        assert re_reg.pk != first.pk


class TestEventsAPI:
    def test_public_list_hides_unpublished_and_supports_filters_and_search(self, api_client):
        pub_tech = EventFactory(
            title="Django Summit", category=Event.Category.TECH, is_published=True
        )
        EventFactory(title="Music Night", category=Event.Category.MUSIC, is_published=True)
        EventFactory(title="Draft Secret", category=Event.Category.TECH, is_published=False)

        res = api_client.get("/api/events/?category=tech&upcoming=true&search=Django")
        assert res.status_code == 200
        results = res.json()["results"]
        assert [item["id"] for item in results] == [pub_tech.id]

    def test_detail_by_id_and_slug_computes_seats_left(self, api_client):
        event = EventFactory(title="Cloud Native Day", capacity=5)
        RegistrationFactory.create_batch(2, event=event, status=Registration.Status.CONFIRMED)
        RegistrationFactory(event=event, status=Registration.Status.CANCELLED)

        by_id = api_client.get(f"/api/events/{event.id}/")
        assert by_id.status_code == 200
        assert by_id.json()["seats_taken"] == 2
        assert by_id.json()["seats_left"] == 3
        assert by_id.json()["is_registration_open"] is True

        by_slug = api_client.get(f"/api/events/{event.slug}/")
        assert by_slug.status_code == 200
        assert by_slug.json()["id"] == event.id

    def test_organizer_permissions_and_capacity_shrink_guard(self, api_client):
        owner = OrganizerFactory()
        other_organizer = OrganizerFactory()
        attendee = UserFactory()
        event = EventFactory(organizer=owner, capacity=3)
        RegistrationFactory.create_batch(2, event=event, status=Registration.Status.CONFIRMED)

        api_client.force_authenticate(user=attendee)
        now = timezone.now()
        create_res = api_client.post(
            "/api/events/",
            {
                "title": "Blocked Event",
                "description": "Nope",
                "category": "tech",
                "venue": "Online",
                "start_at": (now + timedelta(days=5)).isoformat(),
                "end_at": (now + timedelta(days=5, hours=2)).isoformat(),
                "registration_deadline": (now + timedelta(days=4)).isoformat(),
                "capacity": 20,
            },
            format="json",
        )
        assert create_res.status_code == 403

        api_client.force_authenticate(user=other_organizer)
        forbidden = api_client.patch(f"/api/events/{event.id}/", {"title": "Hijack"}, format="json")
        assert forbidden.status_code == 403

        api_client.force_authenticate(user=owner)
        shrink = api_client.patch(f"/api/events/{event.id}/", {"capacity": 1}, format="json")
        assert shrink.status_code == 400
        assert shrink.json()["error"]["code"] == "VALIDATION_ERROR"

        ok = api_client.patch(f"/api/events/{event.id}/", {"capacity": 2}, format="json")
        assert ok.status_code == 200
        assert ok.json()["capacity"] == 2


class TestRegistrationWorkflow:
    def test_register_waitlist_cancel_promotion_re_register_and_email(
        self, api_client, django_capture_on_commit_callbacks
    ):
        event = EventFactory(capacity=1)
        u1 = UserFactory(email="u1@example.com")
        u2 = UserFactory(email="u2@example.com")

        unauth = api_client.post(f"/api/events/{event.id}/register/")
        assert unauth.status_code == 401

        api_client.force_authenticate(user=u1)
        with django_capture_on_commit_callbacks(execute=True):
            r1 = api_client.post(
                f"/api/events/{event.id}/register/", {"notes": "Vegetarian"}, format="json"
            )
        assert r1.status_code == 201
        assert r1.json()["status"] == "confirmed"
        assert r1.json()["ticket_code"]
        assert len(mail.outbox) == 1

        my_list = api_client.get("/api/registrations/me/?status=confirmed&upcoming=true")
        assert my_list.status_code == 200
        assert my_list.json()["count"] == 1

        detail = api_client.get(f"/api/registrations/{r1.json()['id']}/")
        assert detail.status_code == 200

        dup = api_client.post(f"/api/events/{event.id}/register/")
        assert dup.status_code == 409
        assert dup.json()["error"]["code"] == "ALREADY_REGISTERED"

        api_client.force_authenticate(user=u2)
        with django_capture_on_commit_callbacks(execute=True):
            r2 = api_client.post(f"/api/events/{event.id}/register/")
        assert r2.status_code == 201
        assert r2.json()["status"] == "waitlisted"

        wrong_cancel = api_client.post(f"/api/registrations/{r1.json()['id']}/cancel/")
        assert wrong_cancel.status_code == 403

        api_client.force_authenticate(user=u1)
        mail.outbox.clear()
        with django_capture_on_commit_callbacks(execute=True):
            cancel_res = api_client.post(f"/api/registrations/{r1.json()['id']}/cancel/")
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "cancelled"

        promoted = Registration.objects.get(pk=r2.json()["id"])
        assert promoted.status == Registration.Status.CONFIRMED
        assert any("u2@example.com" in m.to for m in mail.outbox)

        r1_again = api_client.post(f"/api/events/{event.id}/register/")
        assert r1_again.status_code == 201
        assert r1_again.json()["status"] == "waitlisted"

    def test_closed_deadline_csv_export_and_idempotent_seed_demo(self, api_client):
        now = timezone.now()
        organizer = OrganizerFactory()
        past_deadline_event = EventFactory(
            organizer=organizer,
            start_at=now + timedelta(days=2),
            end_at=now + timedelta(days=2, hours=3),
            registration_deadline=now - timedelta(hours=1),
        )
        attendee = UserFactory()
        api_client.force_authenticate(user=attendee)
        closed = api_client.post(f"/api/events/{past_deadline_event.id}/register/")
        assert closed.status_code == 409
        assert closed.json()["error"]["code"] == "REGISTRATION_CLOSED"

        open_event = EventFactory(organizer=organizer, capacity=10)
        RegistrationFactory(event=open_event, user=attendee, status=Registration.Status.CONFIRMED)

        assert api_client.get(f"/api/events/{open_event.id}/registrations/").status_code == 403

        api_client.force_authenticate(user=organizer)
        json_list = api_client.get(f"/api/events/{open_event.id}/registrations/?status=confirmed")
        assert json_list.status_code == 200
        assert json_list.json()["count"] == 1

        csv_res = api_client.get(f"/api/events/{open_event.id}/registrations/?format=csv")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res["Content-Type"]
        assert attendee.email in csv_res.content.decode("utf-8")

        call_command("seed_demo")
        user_count = User.objects.count()
        call_command("seed_demo")
        assert User.objects.count() == user_count
