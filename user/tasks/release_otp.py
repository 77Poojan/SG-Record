# tasks/release_otp.py
from celery import shared_task


@shared_task(name="release-otp")
def release_otp(user_id):
    from ..models import User

    user = User.objects.get(id=user_id)
    user.otp = None
    user.save()
