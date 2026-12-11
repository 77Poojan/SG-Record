import logging

from core.constants import TM_APPS
from role.models import Role
from user.models import User, UserTypeChoices

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework.generics import (
    CreateAPIView,
    ListAPIView,
    RetrieveUpdateDestroyAPIView,
)

from role.serializers.role_serializers import (
    RoleCreateSerializer,
    RoleListSerializer,
    RoleUpdateSerializer,
)
from core.permissions import (
    AdminAccessPermission,
    CustomDjangoModelPermissions,
)

from django.db.models import Q
from django.contrib.contenttypes.models import ContentType


logger = logging.getLogger('view')


# Create your views here.
class RoleCreateView(CreateAPIView):
    permission_classes = (AdminAccessPermission, CustomDjangoModelPermissions,)
    serializer_class = RoleCreateSerializer
    queryset = Role.objects.all()

    def post(self, request, *args, **kwargs):
        try:
            try:
                request.data._mutable = True
            except:
                pass
            request.data["created_by"] = request.user.id
            return super().post(request, *args, **kwargs)
        except ValidationError as e:
            return Response({"error": e.detail}, status=status.HTTP_400_BAD_REQUEST)


class RoleListView(ListAPIView):
    permission_classes = (AdminAccessPermission, CustomDjangoModelPermissions)
    # filter_backends = [SearchFilter, DjangoFilterBackend]
    # filterset_fields = [
    #     'id',
    #     'uuid',
    #     'root_user',
    #     'created_by',
    #     'updated_by',
    # ]
    # search_fields = ['name',]
    serializer_class = RoleListSerializer
    queryset = Role.objects.all()


class RoleRetrieveUpdateDeleteView(RetrieveUpdateDestroyAPIView):
    permission_classes = (CustomDjangoModelPermissions,)
    lookup_field = 'uuid'
    queryset = Role.objects.all()

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return RoleUpdateSerializer
        else:
            return RoleListSerializer

    def put(self, request, *args, **kwargs):
        request.data['updated_by'] = request.user.id
        return super().update(request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        request.data['updated_by'] = request.user.id
        return super().partial_update(request, *args, **kwargs)

    def get_queryset(self):
        objects = super().get_queryset()
        if self.request.user.user_type == UserTypeChoices.OWNER:
            objects = objects.filter(root_user_id=self.request.user)
        return objects

    def destroy(self, request, *args, **kwargs):
        object = self.get_object()

        users_with_permission = User.objects.filter(
            Q(id=object.root_user_id))

        for user in users_with_permission:
            user.user_permissions.clear()

        user = User.objects.filter(roles_id=object.id).update(roles_id=None)
        return super().destroy(request, *args, **kwargs)


class PermissionListView(APIView):
    def get(self, request, *args, **kwargs):
        APP_LABELS = list(set(TM_APPS))

        content_type = ContentType.objects.filter(
            app_label__in=APP_LABELS
        )

        group_by_value = {}
        
        roles = Role.objects.filter(root_user_id=request.user.id)

        for value in content_type:
            codename = f"{value.model}"

            codenames = [
                f"access_{codename}",
                f"modify_{codename}"
            ]

            if roles:
                for role in roles:
                    permission = role.permissions.filter(
                        codename__in=codenames)
                    result = []
                    for perm in permission:
                        result.append({
                            'id': perm.id,
                            'codename': perm.codename,
                            'name': perm.name
                        })

                if result != []:
                    if codename not in group_by_value.keys():
                        group_by_value[codename] = result
        return Response(group_by_value, status=status.HTTP_200_OK)