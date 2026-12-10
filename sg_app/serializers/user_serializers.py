from datetime import datetime, timedelta

import pytz
from django.contrib.auth import authenticate
from django.contrib.auth import password_validation as validators
from django.core.exceptions import ValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import (
    TokenObtainPairSerializer,
    TokenVerifySerializer,
)
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import UntypedToken

if api_settings.BLACKLIST_AFTER_ROTATION:
    from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken


from sg_app.models import DefaultRoleNames, OTPUser, Role, User, UserTypeChoices
from sg_app.tasks.user_activation_after_failed_attempts import activate_user
from sg_record import settings

from .role_serializers import RoleListSerializer

jwt_encode_handler = api_settings.JSON_ENCODER


class CustomJWTUserAuthSerializer(TokenObtainPairSerializer):
    """
    Serializer class to authenticate users
    """

    username_field = "email"
    user_type = serializers.CharField()

    def validate(self, attrs):
        user_email = attrs.get("email")
        password = attrs.get("password")
        user_type = attrs.get("user_type")
        user_obj = User.objects.filter(email=user_email, user_type=user_type).first()
        msg = {}

        if user_obj:
            credentials = {"username": user_obj.username, "password": password}

            if not all(credentials.values()):
                raise serializers.ValidationError(
                    "Must include 'email' and 'password'."
                )

            user = authenticate(**credentials)

            if user:
                if (
                    user_obj.first_login_attempt_datetime
                    or user_obj.total_failed_login_attempts != 0
                ):
                    user_obj.total_failed_login_attempts = 0
                    user_obj.first_login_attempt_datetime = None
                    user_obj.save()

                token = super().get_token(user)

                token_data = {
                    "refresh_token": str(token),
                    "access_token": str(token.access_token),
                }
                # if user_obj.user_permissions:
                #     permissions = user_obj.user_permissions.all()
                #     permission_serializer = PermissionSerializer(
                #         permissions, many=True)

                #     token_data["user"] = {
                #         **model_to_dict(user_obj, exclude=['user_permissions', 'groups']),
                #         "user_permissions": permission_serializer.data
                #     }

                # else:
                #     token_data["user"] = model_to_dict(
                #         user_obj,  exclude=['groups'])

                return token_data

            else:
                reattempt_msg = ""

                if user_obj.is_active:
                    user_obj.total_failed_login_attempts += 1
                    user_obj.last_login_attempt_datetime = datetime.now()
                    user_obj.save()

                    if user_obj.total_failed_login_attempts == 1:
                        user_obj.first_login_attempt_datetime = datetime.now()
                        activate_user.apply_async(
                            args=(user_obj.id,),
                            countdown=60 * settings.USER_ACTIVATION_DELAY_MIN,
                        )

                    elif (
                        user_obj.total_failed_login_attempts
                        == settings.MAX_NUMBER_OF_FAILED_LOGIN_ATTEMPTS
                    ):
                        user_obj.is_active = False
                        reattempt_msg = custom_login_reattempt_message(user_obj)

                    if (
                        not reattempt_msg
                        and user_obj.total_failed_login_attempts
                        < settings.MAX_NUMBER_OF_FAILED_LOGIN_ATTEMPTS
                    ):
                        remaining_attempts = (
                            settings.MAX_NUMBER_OF_FAILED_LOGIN_ATTEMPTS
                            - user_obj.total_failed_login_attempts
                        )
                        reattempt_msg = {
                            "total_failed_login_attempts": f"You have {remaining_attempts} attempt(s) left."
                        }

                    user_obj.save()
                    raise ValidationError(reattempt_msg)

                else:
                    if user_obj.total_failed_login_attempts > 0:
                        reattempt_msg = custom_login_reattempt_message(user_obj)
                        raise ValidationError(reattempt_msg)

                    raise ValidationError(f"User is inactive for {user_obj.email}.")

        else:
            msg["email"] = (
                f"There is no {user_type.lower().capitalize()} account associated with this email."
            )
            raise serializers.ValidationError(msg)


def custom_login_reattempt_message(user_obj):
    current_datetime = datetime.now(pytz.utc)

    difference_datetime = (
        user_obj.first_login_attempt_datetime
        + timedelta(minutes=settings.USER_ACTIVATION_DELAY_MIN)
    ) - current_datetime

    if difference_datetime.seconds > 0:
        minute_value, second_value = divmod(difference_datetime.seconds, 60)

        msg = {}

        if minute_value and minute_value > 0:
            msg["total_failed_login_attempts"] = (
                f"Your account is disabled due to multiple failed login attempts. Please try again after {minute_value} minute(s)."
            )

        elif minute_value == 0 and second_value > 0:
            msg["total_failed_login_attempts"] = (
                f"Your account is disabled due to multiple failed login attempts. Please try again after {second_value} second(s)."
            )

    return msg


class CustomTokenVerifySerializer(TokenVerifySerializer):
    """
    Serializer class to verify user refresh or access token
    """

    token = serializers.CharField()

    def validate(self, attrs):
        token = UntypedToken(attrs["token"])

        if (
            api_settings.BLACKLIST_AFTER_ROTATION
            and "rest_framework_simplejwt.token_blacklist" in settings.INSTALLED_APPS
        ):
            jti = token.get(api_settings.JTI_CLAIM)
            if BlacklistedToken.objects.filter(token__jti=jti).exists():
                raise ValidationError("Token is blacklisted")

        user_data = User.objects.filter(id=token.payload["user_id"]).values().first()

        return {"token": str(token), "user_data": user_data}


class UserCreateSerializer(serializers.ModelSerializer):
    """Register non-administrator user accounts through the public endpoint."""

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "password", "user_type")

    def validate_user_type(self, value):
        """Prevent public registration from creating administrator accounts."""
        if value == UserTypeChoices.ADMIN:
            raise serializers.ValidationError(
                "Administrator accounts cannot be registered through this endpoint."
            )
        return value

    def validate(self, attrs):
        password = attrs.get("password")

        # Define the desired combination of letters, special characters, and numbers
        has_special_character = False

        # Check each character in the password
        for char in password:
            if not char.isalpha() and not char.isdigit():
                has_special_character = True

        errors = {}

        # Check the combination and length
        if not has_special_character:
            errors["password"] = [
                "The password must contain at least one special character"
            ]
            raise ValidationError(errors)

        if len(password) < 8:
            errors["password"] = ["The password must be at least 8 characters long"]
            raise ValidationError(errors)

        return super().validate(attrs)

    def create(self, validated_data):
        validated_data["username"] = (
            validated_data["user_type"].lower() + "_" + validated_data["email"]
        )
        username = validated_data["username"]
        user_object = User.objects.filter(username=username).exists()

        if user_object:
            errors = {}
            errors["email"] = ["user with this email already exists"]
            raise (serializers.ValidationError(errors))

        user = User.objects.create(**validated_data)

        if user.user_type == UserTypeChoices.ARTIST:
            artist_role = Role.objects.filter(name=DefaultRoleNames.SG_ARTIST).first()

            if artist_role:
                user.roles = artist_role

        elif user.user_type == UserTypeChoices.ADMIN and user.is_root_user:
            admin_role = Role.objects.filter(name=DefaultRoleNames.SG_ADMIN).first()
            if admin_role:
                user.roles = admin_role

        else:
            user.is_active = False

        user.set_password(validated_data["password"])
        user.user_verified = True
        user.save()

        if user.roles:
            user.user_permissions.set(user.roles.permissions.all())

        return user


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer class for changing logged in user password
    """

    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), required=True
    )
    old_password = serializers.CharField(required=True)
    password1 = serializers.CharField(required=True)
    password2 = serializers.CharField(required=True)

    def validate(self, attrs):
        if not attrs["user"].check_password(attrs["old_password"]):
            errors = {}
            errors["old_password"] = "Old password doesn't match!"
            raise serializers.ValidationError(errors)

        try:
            validators.validate_password(password=attrs["password1"])
        except ValidationError as err:
            errors = {}
            errors["password1"] = list(err.messages)
            raise serializers.ValidationError(errors)

        try:
            validators.validate_password(password=attrs["password2"])
        except ValidationError as err:
            errors = {}
            errors["password2"] = list(err.messages)
            raise serializers.ValidationError(errors)

        if attrs["password1"] != attrs["password2"]:
            errors = {}
            errors["password1"] = "Password and Confirm password not matched!"
            errors["password2"] = "Password and Confirm password not matched!"
            raise serializers.ValidationError(errors)

        return super().validate(attrs)


class ResendEmailSerializer(serializers.Serializer):
    """
    Serializer class re-sending activation email and forgot password
    """

    email = serializers.EmailField(required=True)

    def validate(self, attrs):
        validated_data = super().validate(attrs)
        user = User.objects.filter(email=validated_data["email"]).first()
        validated_data["user"] = user
        return validated_data


class PasswordResetSerializer(serializers.Serializer):
    """
    Serializer class for password reset
    """

    email = serializers.EmailField(required=True)
    code = serializers.CharField(required=True)
    password = serializers.CharField(required=True)
    user_type = serializers.CharField(required=True)

    def validate(self, attrs):
        validated_data = super().validate(attrs)
        user = User.objects.filter(
            email=validated_data["email"], user_type=validated_data["user_type"]
        ).first()

        if user:
            secret_code = validated_data["code"]
            if secret_code != user.password_reset_token:
                errors = {}
                errors["code"] = "Password reset code not matched or already used!"
                raise serializers.ValidationError(errors)

            current_date = datetime.now(pytz.utc)
            processing_date = user.password_reset_token_time + timedelta(
                minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_TIME
            )

            if current_date > processing_date:
                errors = {}
                errors["code"] = "Password reset code timeout!"
                raise serializers.ValidationError(errors)

            try:
                validators.validate_password(password=attrs["password"])

            except ValidationError as err:
                errors = {}
                errors["password"] = list(err.messages)
                raise serializers.ValidationError(errors)

            validated_data["user"] = user
            return validated_data

        else:
            validated_data["user"] = None
            return validated_data


class UserListSerializer(serializers.ModelSerializer):
    """
    Serializers class for User model
    """

    user_detail = RoleListSerializer(source="roles", read_only=True)

    class Meta:
        model = User
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "roles",
            "last_login",
            "is_active",
            "is_staff",
            "is_superuser",
            "user_verified",
            "is_blocked",
            "updated_by",
            "created_at",
            "updated_at",
        )
        extra_kwargs = {"password": {"write_only": True}}


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializers class for updating user
    """

    class Meta:
        model = User
        fields = "__all__"
        read_only_fields = (
            "id",
            "uuid",
            "username",
            "email",
            "user_type",
            "root_user",
            "skip_otp",
            "is_active",
            "is_staff",
            "is_root_user",
            "is_superuser",
            "is_blocked",
            "user_verified",
            "email_verified",
            "created_by",
            "created_at",
            "updated_at",
        )

    def update(self, instance, validated_data):
        """
        If roles are updated then update user permissions
        """
        new_roles = validated_data.get("roles", None)

        User.objects.filter(id=instance.id).update(**validated_data)
        user = User.objects.get(id=instance.id)

        if new_roles and (
            user.user_type == UserTypeChoices.ARTIST
            or user.user_type == UserTypeChoices.ADMIN
        ):
            user.user_permissions.clear()
            user.user_permissions.set(user.roles.permissions.all())
        return user


class ArtistUserListSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "username", "first_name", "last_name", "user_rating"]


# serializers/user_serializers.py
class OTPUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = OTPUser
        fields = ["email", "first_name", "last_name", "phone_number", "username"]


class OTPSerializer(serializers.Serializer):
    otp_code = serializers.IntegerField()
