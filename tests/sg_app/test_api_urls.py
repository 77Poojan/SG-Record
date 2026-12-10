from uuid import uuid4

import pytest
from django.urls import resolve, reverse
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from sg_app import views


@pytest.mark.parametrize(
    ("name", "kwargs", "expected_view"),
    (
        ("role-list", {}, views.RoleListView),
        ("token-obtain", {}, TokenObtainPairView),
        ("token-refresh", {}, TokenRefreshView),
        ("token-verify", {}, TokenVerifyView),
        ("user-register", {}, views.UserRegisterView),
        ("user-logout", {}, views.UserLogoutView),
        ("user-list", {}, views.UserListView),
        ("user-detail", {"uuid": uuid4()}, views.UserDetailView),
        ("change-password", {}, views.ChangePasswordView),
        ("forgot-password", {}, views.ForgotPasswordView),
        ("reset-password", {}, views.PasswordResetView),
        ("artist-list", {}, views.ArtistUserList),
        ("artist-song-list", {}, views.ArtistSongList),
        ("create_payment_intent", {}, views.CreatePaymentIntentView),
        ("register_otp_user", {}, views.OTPUserCreateView),
        ("verify_otp_user", {}, views.OTPVerifyView),
    ),
)
def test_named_api_urls_resolve_to_their_views(name, kwargs, expected_view):
    """Named API routes should resolve to their declared view classes."""
    match = resolve(reverse(name, kwargs=kwargs))

    assert match.url_name == name
    assert match.func.view_class is expected_view


@pytest.mark.parametrize(
    ("route_name", "kwargs"),
    (
        ("schema-json", {"format": ".json"}),
        ("schema-swagger-ui", {}),
        ("schema-redoc", {}),
    ),
)
def test_api_documentation_routes_are_available(client, route_name, kwargs):
    """Expose schema and rendered API documentation while DEBUG is enabled."""
    response = client.get(reverse(route_name, kwargs=kwargs))

    assert response.status_code == 200
    if route_name == "schema-json":
        schema = response.json()
        assert schema["info"]["title"] == "SG Record API"
        assert (
            "Create a user account"
            in schema["paths"]["/user/register/"]["post"]["description"]
        )
