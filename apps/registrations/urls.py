from django.urls import path

from .views import MyRegistrationsListView, RegistrationCancelView, RegistrationDetailView

urlpatterns = [
    path("me/", MyRegistrationsListView.as_view(), name="my-registrations"),
    path("<int:pk>/", RegistrationDetailView.as_view(), name="registration-detail"),
    path("<int:pk>/cancel/", RegistrationCancelView.as_view(), name="registration-cancel"),
]
