from django.urls import path

from .views import (
    EventDetailView,
    EventListCreateView,
    EventRegisterView,
    EventRegistrationsListView,
)

urlpatterns = [
    path("", EventListCreateView.as_view(), name="event-list-create"),
    path("<str:id_or_slug>/", EventDetailView.as_view(), name="event-detail"),
    path("<str:id_or_slug>/register/", EventRegisterView.as_view(), name="event-register"),
    path(
        "<str:id_or_slug>/registrations/",
        EventRegistrationsListView.as_view(),
        name="event-registrations",
    ),
]
