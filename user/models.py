"""User app database models and OTP signal handlers."""

import random, uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.core.mail import send_mail
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from sg_record.settings import RELEASE_OTP_TIME_SECOND
from core.models import TimeStampModel
from user.tasks.release_otp import release_otp


class DefaultRoleNames(models.TextChoices):
    """Names reserved for application roles."""

    SG_ADMIN = "SG_ADMIN", "SG_ADMIN"
    SG_ARTIST = "SG_ARTIST", "SG_ARTIST"


class UserTypeChoices(models.TextChoices):
    """Supported account types."""

    ADMIN = "ADMIN", "ADMIN"
    RECORD_USER = "RECORD_USER", "RECORD_USER"
    ARTIST = "ARTIST", "ARTIST"


class User(AbstractUser, TimeStampModel):
    """Application user account."""

    email = models.EmailField(max_length=255, null=False, blank=False)
    email_verified = models.BooleanField(default=False)
    first_name = models.CharField(max_length=50, null=False, blank=False)
    last_name = models.CharField(max_length=50, null=False, blank=False)
    password = models.CharField(max_length=255, null=False, blank=False)

    user_verified = models.BooleanField(default=False)
    skip_otp = models.BooleanField(default=False)
    otp = models.IntegerField(null=True, blank=True)
    otp_verified = models.BooleanField(default=False)
    phone_number = models.TextField(max_length=15, blank=True, default="")

    user_type = models.CharField(
        max_length=255,
        choices=UserTypeChoices.choices,
        default=UserTypeChoices.RECORD_USER.value,
    )
    user_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )

    root_user = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="user_root",
    )

    is_root_user = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)

    total_failed_login_attempts = models.IntegerField(default=0, blank=True, null=True)
    first_login_attempt_datetime = models.DateTimeField(blank=True, null=True)
    last_login_attempt_datetime = models.DateTimeField(blank=True, null=True)

    password_reset_token = models.CharField(null=True, blank=True, max_length=6)
    password_reset_token_time = models.DateTimeField(blank=True, null=True)
    email_verification_code = models.CharField(null=True, blank=True, max_length=6)
    email_verification_code_time = models.DateTimeField(blank=True, null=True)

    roles = models.ForeignKey(
        "sg_app.Role",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="user_roles",
    )

    jwt_secret = models.UUIDField(default=uuid.uuid4)

    class Meta:
        unique_together = (
            "user_type",
            "email",
        )
        default_permissions = ()
        permissions = (
            ("access_user", "Can list and get user"),
            ("modify_user", "Can create, update and delete user"),
        )
        ordering = ("-created_at",)

    def __str__(self):
        return self.username


@receiver(post_save, sender=User)
def set_superuser_extra_fields(_sender, instance, created, **_kwargs):
    """Configure permissions and profile fields for a new superuser."""
    if created and instance.is_superuser:
        instance.user_type = "ADMIN"
        instance.username = instance.user_type.lower() + "_" + instance.email
        instance.user_verified = True
        instance.is_root_user = True
        instance.email_verified = True
        instance.skip_otp = True
        all_permissions = Permission.objects.all()
        instance.user_permissions.set(all_permissions)
        instance.save()


@receiver(post_save, sender=User)
def add_otp(_sender, instance, created, **_kwargs):
    """Create and dispatch an OTP for newly created OTP registrations."""
    if created and instance.phone_number:
        instance.otp = generate_unique_otp()
        instance.save()
        release_otp.apply_async(args=(instance.id,), countdown=RELEASE_OTP_TIME_SECOND)
        send_otp(instance.otp, instance.email)


def generate_unique_otp():
    """Generate an unused five-digit OTP."""
    while True:
        otp = random.randint(10000, 99999)
        if not User.objects.filter(otp=otp).exists():
            return otp


def send_otp(otp, email):
    """Send an OTP code to the user's email address."""
    subject = "Your OTP Code"
    message = f"Your OTP is: {otp}"
    from_email = settings.DEFAULT_FROM_EMAIL
    send_mail(subject, message, from_email, [email])
    