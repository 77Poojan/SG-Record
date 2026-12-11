from celery import shared_task

from sg_app.models import User


@shared_task(name="user_password_token_reset")
def reset_user_password_token_fields(user_id):
    reset_user = User.objects.get(id=user_id)
    if reset_user.password_reset_token or reset_user.password_reset_token_time:
        reset_user.password_reset_token_time = None
        reset_user.password_reset_token = None
        reset_user.save()
