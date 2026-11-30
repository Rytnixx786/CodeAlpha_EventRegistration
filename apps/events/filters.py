import django_filters
from django.utils import timezone

from .models import Event


class EventFilter(django_filters.FilterSet):
    category = django_filters.ChoiceFilter(choices=Event.Category.choices)
    upcoming = django_filters.BooleanFilter(method="filter_upcoming")
    date_from = django_filters.IsoDateTimeFilter(field_name="start_at", lookup_expr="gte")
    date_to = django_filters.IsoDateTimeFilter(field_name="start_at", lookup_expr="lte")

    class Meta:
        model = Event
        fields = ["category", "is_online", "upcoming", "date_from", "date_to"]

    def filter_upcoming(self, queryset, _name, value):
        if value is True:
            return queryset.filter(start_at__gt=timezone.now())
        if value is False:
            return queryset.filter(start_at__lte=timezone.now())
        return queryset
