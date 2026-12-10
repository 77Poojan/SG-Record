from django.conf.urls.static import static
from django.urls import include, path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from sg_app import views
from sg_app.serializers.user_serializers import (
    CustomJWTUserAuthSerializer,
    CustomTokenVerifySerializer,
)
from sg_record import settings

urlpatterns = [
    path("o/", include("oauth2_provider.urls", namespace="oauth2_provider")),
    # path('create-role/', views.RoleCreateView.as_view(), name='create-role'),
    path("role-list/", views.RoleListView.as_view(), name="role-list"),
    path(
        "token-auth/",
        TokenObtainPairView.as_view(serializer_class=CustomJWTUserAuthSerializer),
        name="token-obtain",
    ),
    path("token-refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path(
        "token-verify/",
        TokenVerifyView.as_view(serializer_class=CustomTokenVerifySerializer),
        name="token-verify",
    ),
    path("user/register/", views.UserRegisterView.as_view(), name="user-register"),
    path("logout/", views.UserLogoutView.as_view(), name="user-logout"),
    path("user/list/", views.UserListView.as_view(), name="user-list"),
    path("user/<uuid:uuid>/", views.UserDetailView.as_view(), name="user-detail"),
    path(
        "user/change-password/",
        views.ChangePasswordView.as_view(),
        name="change-password",
    ),
    path(
        "user/forgot-password/",
        views.ForgotPasswordView.as_view(),
        name="forgot-password",
    ),
    path(
        "user/reset-password/", views.PasswordResetView.as_view(), name="reset-password"
    ),
    path("user/artist-list/", views.ArtistUserList.as_view(), name="artist-list"),
    path("song/song-list/", views.ArtistSongList.as_view(), name="artist-song-list"),
    path(
        "create-payment-intent/",
        views.CreatePaymentIntentView.as_view(),
        name="create_payment_intent",
    ),
    path(
        "register-otp-user/",
        views.OTPUserCreateView.as_view(),
        name="register_otp_user",
    ),
    path("verify-otp/", views.OTPVerifyView.as_view(), name="verify_otp_user"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
