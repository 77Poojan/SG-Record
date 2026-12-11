from django.conf.urls.static import static
from django.urls import include, path
from sg_record import settings

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

from user import views
from user.serializers.user_serializers import (
    CustomJWTUserAuthSerializer,
    CustomTokenVerifySerializer,
)


oauth_urls = [
    path("o/", include("oauth2_provider.urls", namespace="oauth2_provider")),   
    
]

token_urls = [
    path("token-auth/",
        TokenObtainPairView.as_view(serializer_class=CustomJWTUserAuthSerializer),
        name="token-obtain"),
    path("token-refresh/", 
        TokenRefreshView.as_view(), 
        name="token-refresh"),
    path(
        "token-verify/",
        TokenVerifyView.as_view(serializer_class=CustomTokenVerifySerializer),
        name="token-verify",
    ),
]

user_urls = [
    path("user/register/", views.UserRegisterView.as_view(), name="user-register"),
    path("logout/", views.UserLogoutView.as_view(), name="user-logout"),
    
    path("register-otp-user/", views.OTPUserCreateView.as_view(), name="register_otp_user"),
    path("verify-otp/", views.OTPVerifyView.as_view(), name="verify_otp_user"),
    
    path("user/change-password/", views.ChangePasswordView.as_view(), name="change-password"),
    path("user/forgot-password/",views.ForgotPasswordView.as_view(), name="forgot-password"),
    path("user/reset-password/", views.PasswordResetView.as_view(),name="reset-password"),
    
    path("user/<uuid:uuid>/", views.UserDetailView.as_view(), name="user-detail"),
    path("user/list/", views.UserListView.as_view(), name="user-list"),
    path("user/artist-list/", views.ArtistUserList.as_view(), name="artist-list"),
]

urlpatterns = [oauth_urls, token_urls, user_urls]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)