import oauth2_provider.views as oauth2_views
from django.urls import  path, re_path
from core.views import *


oauth2_endpoint_views = [
    re_path(r"^token/$", oauth2_views.TokenView.as_view(), name="token"),
    re_path(r"^revoke_token/$", oauth2_views.RevokeTokenView.as_view(), name="revoke-token"),
    re_path(r"^introspect/$", IntrospectTokenView.as_view(), name="introspect"),
    
    # Application management views
    path(
        "applications/", SGApplicationListView.as_view(), name="sg-application-list"
    ),
    path(
        "applications/register/",
        SGApplicationCreateView.as_view(),
        name="sg-application-register",
    ),
    path(
        "applications/<int:pk>/",
        SGApplicationDetailView.as_view(),
        name="sg-application-detail",
    ),
    path(
        "applications/<int:pk>/delete/",
        SGApplicationDeleteView.as_view(),
        name="sg-application-delete",
    ),
    path(
        "applications/<int:pk>/update/",
        SGApplicationUpdateView.as_view(),
        name="sg-application-update",
    ),
    path(
        "applications/<int:pk>/reset-credentials/",
        SGApplicationResetCredentialsView.as_view(),
        name="sg-application-reset-credentials",
    ),
]