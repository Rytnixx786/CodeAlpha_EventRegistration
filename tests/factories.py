from datetime import timedelta

import factory
from django.utils import timezone

from apps.accounts.models import User
from apps.events.models import Event
from apps.registrations.models import Registration


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    role = User.Role.ATTENDEE

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        raw = extracted or "TestPass123!"
        self.set_password(raw)
        if create:
            self.save(update_fields=["password"])


class OrganizerFactory(UserFactory):
    email = factory.Sequence(lambda n: f"organizer{n}@example.com")
    role = User.Role.ORGANIZER


class EventFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Event

    title = factory.Sequence(lambda n: f"Tech Conference {n}")
    description = "Hands-on backend engineering workshop and networking."
    category = Event.Category.TECH
    venue = "Dhaka Convention Hall"
    is_online = False
    start_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=10))
    end_at = factory.LazyFunction(lambda: timezone.now() + timedelta(days=10, hours=4))
    registration_deadline = factory.LazyFunction(lambda: timezone.now() + timedelta(days=9))
    capacity = 50
    organizer = factory.SubFactory(OrganizerFactory)
    is_published = True


class RegistrationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Registration

    user = factory.SubFactory(UserFactory)
    event = factory.SubFactory(EventFactory)
    status = Registration.Status.CONFIRMED
