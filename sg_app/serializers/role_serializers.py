from django.db.models import Q
from rest_framework import serializers

from ..models import Role, User, UserTypeChoices
from .common_serializers import UserDetailSerializer
from .permission_serializer import PermissionSerializer


class RoleCreateSerializer(serializers.ModelSerializer):
    root_user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            Q(
                Q(user_type=UserTypeChoices.ADMIN)
                & Q(is_active=True)
                & Q(is_superuser=True)
            )
            | Q(
                Q(user_type=UserTypeChoices.ARTIST)
                & Q(is_active=True)
                & Q(user_verified=True)
                & Q(is_root_user=True)
            )
        )
    )

    class Meta:
        model = Role
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "updated_by",
            "created_at",
            "updated_at",
        )

    def create(self, validated_data):
        new_permissions = validated_data.pop("permissions", None)
        role = super().create(validated_data)
        if new_permissions:
            for new_permission in new_permissions:
                role.permissions.add(new_permission)
        return role


class RoleListSerializer(serializers.ModelSerializer):
    """
    Serializers class for listing Role model:
    """

    permissions_detail = PermissionSerializer(
        source="permissions", many=True, read_only=True
    )
    root_user_detail = UserDetailSerializer(source="root_user", read_only=True)

    class Meta:
        model = Role
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "updated_by",
            "created_at",
            "updated_at",
        )
