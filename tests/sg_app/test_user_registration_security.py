import pytest

from sg_app.models import UserTypeChoices
from sg_app.serializers.user_serializers import UserCreateSerializer


def test_public_registration_exposes_only_basic_user_fields():
    serializer = UserCreateSerializer()

    assert set(serializer.fields) == {
        "email",
        "first_name",
        "last_name",
        "password",
        "user_type",
    }


def test_public_registration_rejects_admin_user_type():
    serializer = UserCreateSerializer(
        data={
            "email": "admin@example.test",
            "first_name": "Test",
            "last_name": "Admin",
            "password": "Test-pass-123!",
            "user_type": UserTypeChoices.ADMIN,
            "is_superuser": True,
            "is_staff": True,
            "is_root_user": True,
            "is_active": True,
        }
    )

    assert not serializer.is_valid()
    assert "user_type" in serializer.errors


@pytest.mark.parametrize(
    "user_type",
    (UserTypeChoices.RECORD_USER, UserTypeChoices.ARTIST),
)
def test_public_registration_accepts_non_admin_user_types(user_type):
    serializer = UserCreateSerializer()

    assert serializer.validate_user_type(user_type) == user_type
