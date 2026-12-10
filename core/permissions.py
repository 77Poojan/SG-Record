from rest_framework import permissions

from sg_app.models import (
    UserTypeChoices,
)


class CustomDjangoModelPermissions(permissions.DjangoModelPermissions):
    """
    since we have added access and modify model permission, changing django model permission accordingly
    """

    def __init__(self):
        self.perms_map["GET"] = ["%(app_label)s.access_%(model_name)s"]
        self.perms_map["POST"] = ["%(app_label)s.modify_%(model_name)s"]
        self.perms_map["PUT"] = ["%(app_label)s.modify_%(model_name)s"]
        self.perms_map["PATCH"] = ["%(app_label)s.modify_%(model_name)s"]
        self.perms_map["DELETE"] = ["%(app_label)s.modify_%(model_name)s"]


class IsAuthenticated(permissions.BasePermission):
    """
    Allows access only to authenticated users.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class AdminAccessPermission(permissions.BasePermission):
    """
    Allows access only to authenticated admin user type.
    """

    def has_permission(self, request, view):
        if request.user.is_authenticated:
            return bool(
                request.user.user_type == UserTypeChoices.ADMIN
            )

        else:
            return False


class IsLoggedInUserOrAdminOrCreatedBy(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method == "GET":
            if request.user.is_superuser:
                return True

            return (
                request.user == obj
                or request.user == obj.created_by
                or request.user == obj.root_user
                or request.user.has_perm("user.modify_user")
                or request.user.user_type == UserTypeChoices.ADMIN
            )
