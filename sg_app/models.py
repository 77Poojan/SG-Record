import random
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, Group, Permission
from django.core.mail import send_mail
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver

from .tasks.release_otp import release_otp


class DefaultRoleNames(models.TextChoices):
    SG_ADMIN = "SG_ADMIN", "SG_ADMIN"
    SG_ARTIST = "SG_ARTIST", "SG_ARTIST"


class UserTypeChoices(models.TextChoices):
    ADMIN = "ADMIN", "admin"
    RECORD_USER = "RECORD_USER", "record_user"
    ARTIST = "ARTIST", "artist"


class TimeStampModel(models.Model):
    uuid = models.UUIDField(unique=True, editable=False, default=uuid.uuid4)
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    class Meta:
        abstract = True


class Role(TimeStampModel):
    name = models.CharField(max_length=255)
    root_user = models.ForeignKey(
        "sg_app.User", on_delete=models.CASCADE, related_name="user_roles", null=True
    )

    created_by = models.ForeignKey(
        "sg_app.User",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="role_creator",
    )

    updated_by = models.ForeignKey(
        "sg_app.User",
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="role_updater",
    )

    def __str__(self):
        return self.name

    class Meta:
        # app_label = 'user_data' # if database used is different other than default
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


class User(AbstractUser, TimeStampModel):
    email = models.EmailField(max_length=255, null=False, blank=False)
    email_verified = models.BooleanField(default=False)
    first_name = models.CharField(max_length=50, null=False, blank=False)
    last_name = models.CharField(max_length=50, null=False, blank=False)
    password = models.CharField(max_length=255, null=False, blank=False)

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
    user_verified = models.BooleanField(default=False)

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

    skip_otp = models.BooleanField(default=False)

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
def set_superuser_extra_fields(sender, instance, created, **kwargs):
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


class Artist(models.Model):
    name = models.CharField(null=False, blank=False, max_length=50)
    artist_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )

    def __str__(self):
        return self.name


class Song(models.Model):
    title = models.CharField(max_length=255, null=False, blank=False)
    artist = models.ForeignKey(
        Artist, on_delete=models.CASCADE, related_name="creator", null=True, blank=True
    )

    song_file = models.FileField()
    song_rating = models.DecimalField(
        max_digits=9,
        default=0,
        decimal_places=1,
    )
    song_verified = models.BooleanField(default=False)

    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateField(auto_now=True)

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="added_by",
    )

    class Meta:
        unique_together = (
            "id",
            "title",
        )

        default_permissions = ()
        permissions = (
            ("access_song", "Can list and get song"),
            ("modify_song", "Can create, update and delete song"),
        )
        ordering = ("-created_at",)

    def __str__(self):
        return self.title


class OTPUser(AbstractUser):
    email = models.EmailField(max_length=25, null=False, blank=False, unique=True)
    email_verified = models.BooleanField(default=False)
    first_name = models.CharField(max_length=50, null=False, blank=False)
    last_name = models.CharField(max_length=50, null=False, blank=False)
    password = models.CharField(max_length=25, null=False, blank=False)
    otp = models.IntegerField(null=True, blank=True)
    otp_verified = models.BooleanField(default=False)
    phone_number = models.TextField(max_length=15, null=False, blank=False)
    user_permissions = models.ManyToManyField(
        Permission,
        related_name="otp_user_permissions_set",  # Add a unique related_name
        blank=True,
    )
    groups = models.ManyToManyField(
        Group,
        related_name="otpuser_groups",
        blank=True,
    )

    def __str__(self):
        return self.email


def generate_unique_otp():
    while True:
        otp = random.randint(10000, 99999)  # Generate a random 5-digit OTP
        if not OTPUser.objects.filter(otp=otp).exists():  # Check if OTP is unique
            return otp


def send_otp(otp, email):
    subject = "Your OTP Code"
    message = f"Your OTP is: {otp}"
    from_email = (
        settings.DEFAULT_FROM_EMAIL
    )  # Use the default email configured in settings
    send_mail(subject, message, from_email, [email])


@receiver(post_save, sender=OTPUser)
def add_otp(sender, instance, created, **kwargs):
    if created and instance.phone_number:
        instance.otp = generate_unique_otp()  # Assign a unique OTP
        instance.save()
        release_otp.apply_async(
            args=(instance.id,), countdown=120
        )  # Expire OTP after 120 seconds = 2 minutes
        send_otp(instance.otp, instance.email)  # Send OTP to the user's mobile device
