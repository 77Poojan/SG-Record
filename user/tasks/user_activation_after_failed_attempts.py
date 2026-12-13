from celery import shared_task


@shared_task(name="user_activation_task")
def activate_user(user_id):
    from user.models import User
    activate_user = User.objects.get(id=user_id)
    activate_user.is_active = True
    activate_user.total_failed_login_attempts = 0
    activate_user.first_login_attempt_datetime = None
    activate_user.save()
