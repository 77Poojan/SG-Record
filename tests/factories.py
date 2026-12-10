import factory
from factory.django import DjangoModelFactory

from sg_app.models import User, UserTypeChoices


class UserFactory(DjangoModelFactory):
    """Build User instances with unique test identities and a hashed password."""

    class Meta:
        model = User

    username = factory.Sequence(lambda number: f"test-user-{number}")
    email = factory.Sequence(lambda number: f"user-{number}@example.test")
    first_name = "Test"
    last_name = "User"
    user_type = UserTypeChoices.RECORD_USER
    password = factory.PostGenerationMethodCall("set_password", "Test-pass-123!")
