from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import Event
from apps.registrations.models import Registration

DEMO_PASSWORD = "DemoPassword123!"


class Command(BaseCommand):
    help = "Seed demo users, events (past, upcoming, full, waitlisted), and registrations."

    @transaction.atomic
    def handle(self, *args, **options):
        admin_user, created = User.objects.get_or_create(
            email="admin@codealpha.local",
            defaults={
                "first_name": "System",
                "last_name": "Admin",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password(DEMO_PASSWORD)
            admin_user.save(update_fields=["password"])

        organizers = []
        for idx, name in enumerate([("Nadia", "Karim"), ("Tariq", "Hossain")], start=1):
            org, org_created = User.objects.get_or_create(
                email=f"organizer{idx}@codealpha.local",
                defaults={
                    "first_name": name[0],
                    "last_name": name[1],
                    "role": User.Role.ORGANIZER,
                },
            )
            if org_created:
                org.set_password(DEMO_PASSWORD)
                org.save(update_fields=["password"])
            organizers.append(org)

        attendees = []
        for idx in range(1, 9):
            att, att_created = User.objects.get_or_create(
                email=f"attendee{idx}@codealpha.local",
                defaults={
                    "first_name": f"Attendee{idx}",
                    "last_name": "Demo",
                    "role": User.Role.ATTENDEE,
                },
            )
            if att_created:
                att.set_password(DEMO_PASSWORD)
                att.save(update_fields=["password"])
            attendees.append(att)

        now = timezone.now()
        event_specs = [
            {
                "title": "Django & PostgreSQL Deep Dive",
                "category": Event.Category.TECH,
                "venue": "Dhaka Tech Hub",
                "is_online": False,
                "start_at": now + timedelta(days=7),
                "end_at": now + timedelta(days=7, hours=4),
                "registration_deadline": now + timedelta(days=6),
                "capacity": 3,
                "organizer": organizers[0],
                "is_published": True,
            },
            {
                "title": "Cloud Native Architecture Webinar",
                "category": Event.Category.TECH,
                "venue": "Online",
                "is_online": True,
                "online_link": "https://meet.example.com/cloud-native",
                "start_at": now + timedelta(days=14),
                "end_at": now + timedelta(days=14, hours=2),
                "registration_deadline": now + timedelta(days=13),
                "capacity": 20,
                "organizer": organizers[0],
                "is_published": True,
            },
            {
                "title": "Startup Founder Pitch Night",
                "category": Event.Category.BUSINESS,
                "venue": "Banani Innovation Lab",
                "is_online": False,
                "start_at": now + timedelta(days=10),
                "end_at": now + timedelta(days=10, hours=3),
                "registration_deadline": now + timedelta(days=9),
                "capacity": 2,
                "organizer": organizers[1],
                "is_published": True,
            },
            {
                "title": "Open Source Bootcamp 2026",
                "category": Event.Category.EDUCATION,
                "venue": "BUET Auditorium",
                "is_online": False,
                "start_at": now + timedelta(days=21),
                "end_at": now + timedelta(days=21, hours=6),
                "registration_deadline": now + timedelta(days=19),
                "capacity": 15,
                "organizer": organizers[1],
                "is_published": True,
            },
            {
                "title": "Autumn Acoustic Evening (Past)",
                "category": Event.Category.MUSIC,
                "venue": "Gulshan Amphitheatre",
                "is_online": False,
                "start_at": now - timedelta(days=5),
                "end_at": now - timedelta(days=5) + timedelta(hours=3),
                "registration_deadline": now - timedelta(days=6),
                "capacity": 10,
                "organizer": organizers[0],
                "is_published": True,
            },
            {
                "title": "Internal Organizer Planning Draft",
                "category": Event.Category.OTHER,
                "venue": "TBD",
                "is_online": True,
                "start_at": now + timedelta(days=30),
                "end_at": now + timedelta(days=30, hours=2),
                "registration_deadline": now + timedelta(days=28),
                "capacity": 10,
                "organizer": organizers[1],
                "is_published": False,
            },
        ]

        events = []
        for spec in event_specs:
            event, _ = Event.objects.get_or_create(
                title=spec["title"],
                defaults={
                    **spec,
                    "description": f"Hands-on session: {spec['title']}.",
                },
            )
            events.append(event)

        # Event 0 (capacity=3): 3 confirmed + 2 waitlisted
        for idx, user in enumerate(attendees[:5]):
            Registration.objects.get_or_create(
                user=user,
                event=events[0],
                defaults={
                    "status": (
                        Registration.Status.CONFIRMED if idx < 3 else Registration.Status.WAITLISTED
                    )
                },
            )

        # Event 1 (capacity=20): 6 confirmed
        for user in attendees[:6]:
            Registration.objects.get_or_create(
                user=user,
                event=events[1],
                defaults={"status": Registration.Status.CONFIRMED},
            )

        # Event 2 (capacity=2): 2 confirmed + 2 waitlisted + 1 cancelled
        for idx, user in enumerate(attendees[:5]):
            status_val = (
                Registration.Status.CONFIRMED
                if idx < 2
                else (Registration.Status.WAITLISTED if idx < 4 else Registration.Status.CANCELLED)
            )
            Registration.objects.get_or_create(
                user=user,
                event=events[2],
                defaults={"status": status_val},
            )

        # Event 3: 5 confirmed; Event 4 (past): 4 confirmed
        for user in attendees[2:7]:
            Registration.objects.get_or_create(
                user=user,
                event=events[3],
                defaults={"status": Registration.Status.CONFIRMED},
            )
        for user in attendees[:4]:
            Registration.objects.get_or_create(
                user=user,
                event=events[4],
                defaults={"status": Registration.Status.CONFIRMED},
            )

        self.stdout.write(self.style.SUCCESS("Seeded demo data for Event Registration System."))
        self.stdout.write(
            f"Demo credentials (password for all: {DEMO_PASSWORD}):\n"
            "  Admin:     admin@codealpha.local\n"
            "  Organizer: organizer1@codealpha.local / organizer2@codealpha.local\n"
            "  Attendee:  attendee1@codealpha.local .. attendee8@codealpha.local"
        )
