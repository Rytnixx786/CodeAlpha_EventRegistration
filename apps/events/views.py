import csv
import io

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, renderers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.permissions import IsEventOwnerOrAdmin, IsOrganizerOrAdmin
from apps.registrations.models import Registration
from apps.registrations.serializers import RegistrationCreateSerializer, RegistrationSerializer
from apps.registrations.services import register_for_event

from .filters import EventFilter
from .models import Event
from .serializers import EventSerializer


class AttendeeCSVRenderer(renderers.BaseRenderer):
    media_type = "text/csv"
    format = "csv"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        rows = data.get("results", data) if isinstance(data, dict) else data
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            ["id", "user_email", "user_name", "status", "ticket_code", "registered_at", "notes"]
        )
        if isinstance(rows, list):
            for row in rows:
                writer.writerow(
                    [
                        row.get("id", ""),
                        row.get("user_email", ""),
                        row.get("user_name", ""),
                        row.get("status", ""),
                        row.get("ticket_code", ""),
                        row.get("registered_at", ""),
                        row.get("notes", ""),
                    ]
                )
        return buffer.getvalue()


def get_event_by_id_or_slug(queryset, lookup_value: str) -> Event:
    if lookup_value.isdigit():
        return get_object_or_404(queryset, pk=int(lookup_value))
    return get_object_or_404(queryset, slug=lookup_value)


@extend_schema(tags=["Events"])
class EventListCreateView(generics.ListCreateAPIView):
    serializer_class = EventSerializer
    filterset_class = EventFilter
    search_fields = ["title", "description", "venue"]
    ordering_fields = ["start_at", "created_at", "capacity"]
    ordering = ["start_at"]

    def get_queryset(self):
        qs = Event.objects.select_related("organizer").with_seat_counts()
        user = self.request.user
        if (
            self.request.query_params.get("mine") == "true"
            and user.is_authenticated
            and (user.role in {User.Role.ORGANIZER, User.Role.ADMIN} or user.is_staff)
        ):
            return qs.filter(organizer=user)
        return qs.filter(is_published=True)

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated(), IsOrganizerOrAdmin()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


@extend_schema(tags=["Events"])
class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EventSerializer
    lookup_url_kwarg = "id_or_slug"

    def get_queryset(self):
        qs = Event.objects.select_related("organizer").with_seat_counts()
        user = self.request.user
        if user.is_authenticated and (user.role == User.Role.ADMIN or user.is_staff):
            return qs
        if user.is_authenticated:
            return qs.filter(Q(is_published=True) | Q(organizer=user))
        return qs.filter(is_published=True)

    def get_object(self):
        obj = get_event_by_id_or_slug(self.get_queryset(), self.kwargs["id_or_slug"])
        self.check_object_permissions(self.request, obj)
        return obj

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated(), IsEventOwnerOrAdmin()]


@extend_schema(
    tags=["Registrations"],
    summary="Register current user for an event (auto-waitlists when full)",
    request=RegistrationCreateSerializer,
    responses={201: RegistrationSerializer},
)
class EventRegisterView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, id_or_slug: str):
        event = get_event_by_id_or_slug(Event.objects.filter(is_published=True), id_or_slug)
        serializer = RegistrationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        registration = register_for_event(
            user=request.user,
            event_id=event.id,
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(RegistrationSerializer(registration).data, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["Events"],
    summary="List attendees for an event (organizer/admin; supports ?format=csv)",
)
class EventRegistrationsListView(generics.ListAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.IsAuthenticated, IsEventOwnerOrAdmin]
    renderer_classes = [*generics.ListAPIView.renderer_classes, AttendeeCSVRenderer]

    def get_event(self) -> Event:
        event = get_event_by_id_or_slug(Event.objects.all(), self.kwargs["id_or_slug"])
        self.check_object_permissions(self.request, event)
        return event

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Registration.objects.none()
        event = self.get_event()
        qs = (
            Registration.objects.select_related("user", "event")
            .filter(event=event)
            .order_by("registered_at")
        )
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        return qs
