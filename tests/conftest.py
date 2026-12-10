import pytest

from tests.factories import UserFactory


@pytest.fixture
def user_factory():
    """Return a callable that builds unsaved users with valid test defaults."""
    def make_user(**overrides):
        return UserFactory.build(**overrides)

    return make_user
