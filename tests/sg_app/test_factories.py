def test_user_factory_builds_user_with_unique_identity_and_hashed_password(
    user_factory,
):
    """The pytest factory builds valid unsaved users for isolated tests."""
    first_user = user_factory()
    second_user = user_factory()

    assert first_user.pk is None
    assert first_user.email != second_user.email
    assert first_user.check_password("Test-pass-123!")
