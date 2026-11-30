from rest_framework.permissions import BasePermission

from .models import User


class IsOrganizerOrAdmin(BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.role in {User.Role.ORGANIZER, User.Role.ADMIN} or user.is_staff


class IsEventOwnerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.role == User.Role.ADMIN or user.is_staff:
            return True
        organizer_id = getattr(obj, "organizer_id", None)
        return organizer_id == user.id
