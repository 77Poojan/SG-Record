import calendar

from django.http import JsonResponse
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.hashers import make_password

from rest_framework.views import APIView
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import (
    BasePermission,
    IsAuthenticated,
)

from oauth2_provider.views.generic import ClientProtectedScopedResourceView
from oauth2_provider.contrib.rest_framework import OAuth2Authentication
from oauth2_provider.contrib.rest_framework.permissions import TokenHasScope
from oauth2_provider.models import get_access_token_model
from oauth2_provider.models import Application
from oauth2_provider.generators import generate_client_id, generate_client_secret

from user.models import (
    User,
    UserTypeChoices,
)

from core.serializers.oauth2_serializers import (
    SGApplicationCreateSerializer,
    SGApplicationSerializer,
    SGApplicationUpdateSerializer
)


class SGApplicationAccessPermission(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and (
                request.user.is_superuser
                or request.user.user_type == UserTypeChoices.ADMIN
                or obj.user == request.user
            )
        )
    

class SGApplicationListView(generics.ListAPIView):
    """
    **Class for listing detail of SG application:**

    *If the requesting user is ADMIN or superuser then
        *client id of authorized user is listed
    *If the user is not ADMIN or superuser then
        * detail about SG application creating user is listed

    **Permission Required**
        -Authenticated user
        -ADMIN or superuser
    """
    permission_classes = [IsAuthenticated, SGApplicationAccessPermission, ]
    serializer_class = SGApplicationSerializer
    queryset = Application.objects.all()

    def get_queryset(self):
        if self.request.user.user_type == UserTypeChoices.ADMIN or self.request.user.is_superuser:
            return super().get_queryset()
        else:
            return super().get_queryset().filter(user=self.request.user)


class SGApplicationCreateView(generics.CreateAPIView):
    """
    **Class for registration of SG application:**

    """
    permission_classes = (IsAuthenticated, )
    serializer_class = SGApplicationCreateSerializer
    queryset = Application.objects.all()
    
    def post(self, request, *args, **kwargs):
        application = Application.objects.filter(name=request.data["name"], user=request.user)
        if application.exists():
            return Response({"detail": "Application with this name and user already exists!"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            request.data["user"] = request.user.id
            request.data["client_type"] = "confidential"
            request.data["authorization_grant_type"] = "client-credentials"
            request.data["algorithm"] = "HS256"
            request.data["client_id"] = generate_client_id()
            client_secret = generate_client_secret()
            request.data["client_secret"] = client_secret
            instance = super().create(request, *args, **kwargs)
            instance.data["client_secret"] = client_secret
            return instance


class SGApplicationDetailView(generics.RetrieveAPIView):
    """
    Class for getting SG application
    """
    permission_classes = [IsAuthenticated, SGApplicationAccessPermission, ]
    serializer_class = SGApplicationSerializer
    queryset = Application.objects.all()
    lookup_field = "pk"


class SGApplicationUpdateView(generics.UpdateAPIView):
    """
    Class for updating SG application
    """
    permission_classes = [IsAuthenticated, SGApplicationAccessPermission, ]
    serializer_class = SGApplicationUpdateSerializer
    queryset = Application.objects.all()
    lookup_field = "pk"


class SGApplicationDeleteView(generics.DestroyAPIView):
    """
    Class for deleting SG application
    """
    permission_classes = [IsAuthenticated, SGApplicationAccessPermission, ]
    serializer_class = SGApplicationSerializer
    queryset = Application.objects.all()
    lookup_field = "pk"


class SGApplicationResetCredentialsView(generics.RetrieveAPIView):
    """
    Views for reseting app credentials
    """
    permission_classes = [IsAuthenticated, SGApplicationAccessPermission, ]
    serializer_class = SGApplicationSerializer
    queryset = Application.objects.all()
    lookup_field = "pk"

    def get(self, request, *args, **kwargs):
        application = super().get_object()
        client_secret = generate_client_secret()
        hash_client_secret = make_password(client_secret)
        application.client_secret = hash_client_secret
        application.save()
        serializer = self.serializer_class(application)
        data = serializer.data
        data['client_secret'] = client_secret
        return Response(data, status=status.HTTP_200_OK)


class IntrospectTokenView(ClientProtectedScopedResourceView, APIView):
    authentication_classes = [OAuth2Authentication]
    permission_classes = [TokenHasScope]
    required_scopes = ["introspection"]

    def get(self, request, *args, **kwargs):
        try:
            access_token = str(request.META['HTTP_AUTHORIZATION']).split("Bearer ")[1]
            token = (
                get_access_token_model().objects.select_related("user", "application").get(token=access_token)
            )
        except ObjectDoesNotExist:
            return JsonResponse({"active": False}, status=200)
        else:
            if token.is_valid():
                data = {
                    "active": True,
                    "scope": token.scope,
                    "exp": int(calendar.timegm(token.expires.timetuple())),
                }
                if token.application:
                    data["client_id"] = token.application.client_id
                if token.user:
                    data["username"] = token.user.get_username()
                return JsonResponse(data)
            else:
                return JsonResponse({"active": False}, status=200)