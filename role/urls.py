from django.urls import path

from role.views import (
    RoleCreateView,
    RoleListView,
    RoleRetrieveUpdateDeleteView,
)


urlpatterns = [
    path("create/", RoleCreateView.as_view(), name="create-role"),
    path("list/", RoleListView.as_view(), name="role-list"),
    path("<uuid:uuid>/", RoleRetrieveUpdateDeleteView.as_view(), name="role-retrieve-update-delete"),
]