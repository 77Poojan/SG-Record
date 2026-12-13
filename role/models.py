"""Role model definitions."""

from django.contrib.auth.models import Permission
from django.db import models
from core.models import TimeStampModel


class DefaultRoleNames(models.TextChoices):
    """Names reserved for application roles."""

    SG_ADMIN = "SG_ADMIN", "SG_ADMIN"
    SG_ARTIST = "SG_ARTIST", "SG_ARTIST"
    

class Role(TimeStampModel):
    """Application role and its assigned permissions."""

    name = models.CharField(max_length=255)
    permissions = models.ManyToManyField(Permission)
    root_user = models.ForeignKey(
        "user.User",
        on_delete=models.CASCADE,
        related_name="user_roles",
        null=True,
    )

    created_by = models.ForeignKey(
        "user.User",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="role_creator",
    )
    updated_by = models.ForeignKey(
        "user.User",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="role_updator",
    )

    def __str__(self):
        return self.name

    class Meta:
        unique_together = (
            "name",
            "root_user",
        )
        default_permissions = ()
        permissions = (
            ("access_role", "Can list and get role"),
            ("modify_role", "Can create, update and delete role"),
        )

        ordering = ("-created_at",)