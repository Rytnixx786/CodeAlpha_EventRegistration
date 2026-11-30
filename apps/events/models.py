from django.conf import settings
from django.db import models
from django.db.models import CheckConstraint, Count, F, Q, Value
from django.db.models.functions import Greatest
from django.utils import timezone
from django.utils.text import slugify

from apps.common.models import TimeStampedModel


class EventQuerySet(models.QuerySet):
    def with_seat_counts(self):
        confirmed_q = Q(registrations__status="confirmed")
        return self.annotate(
            seats_taken_count=Count("registrations", filter=confirmed_q),
            seats_left_count=Greatest(
                F("capacity") - Count("registrations", filter=confirmed_q),
                Value(0),
            ),
        )


class Event(TimeStampedModel):
    class Category(models.TextChoices):
        TECH = "tech", "Technology"
        MUSIC = "music", "Music"
        BUSINESS = "business", "Business"
        SPORTS = "sports", "Sports"
        EDUCATION = "education", "Education"
        OTHER = "other", "Other"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=230, unique=True, blank=True)
    description = models.TextField()
    category = models.CharField(max_length=30, choices=Category.choices, default=Category.OTHER)
    venue = models.CharField(max_length=255, blank=True)
    is_online = models.BooleanField(default=False)
    online_link = models.URLField(blank=True, null=True)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    registration_deadline = models.DateTimeField()
    capacity = models.PositiveIntegerField()
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organized_events",
    )
    is_published = models.BooleanField(default=True)
    banner_url = models.URLField(blank=True)

    objects = EventQuerySet.as_manager()

    class Meta:
        ordering = ["start_at"]
        indexes = [
            models.Index(fields=["start_at"]),
            models.Index(fields=["is_published", "start_at"]),
        ]
        constraints = [
            CheckConstraint(
                condition=Q(end_at__gt=F("start_at")),
                name="event_end_after_start",
            ),
            CheckConstraint(
                condition=Q(registration_deadline__lte=F("start_at")),
                name="event_deadline_on_or_before_start",
            ),
            CheckConstraint(
                condition=Q(capacity__gt=0),
                name="event_capacity_positive",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:200] or "event"
            candidate = base_slug
            counter = 2
            while Event.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    @property
    def seats_taken(self) -> int:
        if hasattr(self, "seats_taken_count"):
            return self.seats_taken_count
        return self.registrations.filter(status="confirmed").count()

    @property
    def seats_left(self) -> int:
        if hasattr(self, "seats_left_count"):
            return self.seats_left_count
        return max(0, self.capacity - self.seats_taken)

    @property
    def is_registration_open(self) -> bool:
        now = timezone.now()
        return bool(self.is_published and now <= self.registration_deadline and now < self.start_at)

    def __str__(self) -> str:
        return self.title
