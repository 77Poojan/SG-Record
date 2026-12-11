"""Role serializers for role management APIs."""

from django.db.models import Q
from rest_framework import serializers

from core.serializers.permission_serializers import PermissionSerializer
from role.models import Role
from user.models import User, UserTypeChoices


class UserDetailSerializer(serializers.Serializer):
    """Serialize a user associated with a role."""

    class Meta:
        model = User
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "updated_by",
            "created_at",
            "updated_at",
        )


class RoleCreateSerializer(serializers.ModelSerializer):
    """Create a role and assign its permissions."""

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
        """Create the role, attach permissions, and refresh user permissions."""
        new_permissions = validated_data.pop("permissions", None)

        role = super().create(validated_data)
        instance = User.objects.get(id=role.root_user.id)
        instance.roles_id = role.id
        instance.save()

        if new_permissions:
            for new_permission in new_permissions:
                role.permissions.add(new_permission)

            for user in User.objects.filter(roles_id=role.id):
                role_permissions = user.roles.permissions.all()
                current_permissions = user.user_permissions.all()
                permissions_to_add = role_permissions.difference(
                    current_permissions
                )
                user.user_permissions.add(*permissions_to_add)

        return role


class RoleListSerializer(serializers.ModelSerializer):
    """Serialize role records and related permission/user details."""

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


class RoleUpdateSerializer(serializers.ModelSerializer):
    """Update a role and synchronize affected user permissions."""

    class Meta:
        model = Role
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "created_by",
            "created_at",
            "updated_at",
        )

    def update(self, instance, validated_data):
        """Update the role and replace permissions for assigned users."""
        new_permissions = validated_data.pop("permissions", None)

        role = super().update(instance, validated_data)
        if new_permissions:
            role.permissions.clear()
            role.permissions.set(new_permissions)
            for user in User.objects.filter(roles_id=role.id).all():
                user.user_permissions.clear()
                user.user_permissions.set(user.roles.permissions.all())

        return role
