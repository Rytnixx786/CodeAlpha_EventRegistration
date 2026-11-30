from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Registration
from .serializers import RegistrationSerializer
from .services import cancel_registration


@extend_schema(tags=["Registrations"], summary="List current user's registrations")
class MyRegistrationsListView(generics.ListAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Registration.objects.none()
        qs = Registration.objects.select_related("event", "user").filter(user=self.request.user)
        status_param = self.request.query_params.get("status")
        if status_param:
            qs = qs.filter(status=status_param)
        upcoming = self.request.query_params.get("upcoming")
        if upcoming == "true":
            qs = qs.filter(event__start_at__gt=timezone.now())
        return qs


@extend_schema(tags=["Registrations"], summary="Retrieve one of current user's registrations")
class RegistrationDetailView(generics.RetrieveAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Registration.objects.none()
        return Registration.objects.select_related("event", "user").filter(user=self.request.user)


@extend_schema(
    tags=["Registrations"],
    summary="Cancel a registration and promote earliest waitlisted user",
    request=None,
    responses={200: RegistrationSerializer},
)
class RegistrationCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk: int):
        get_object_or_404(Registration, pk=pk)
        cancelled = cancel_registration(user=request.user, registration_id=pk)
        return Response(RegistrationSerializer(cancelled).data)
