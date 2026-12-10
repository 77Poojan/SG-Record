# tasks/release_otp.py
from celery import shared_task


@shared_task(name="release-otp")
def release_otp(user_id):
    # Import OTPUser locally inside the function to avoid circular import issues
    from ..models import OTPUser

    user = OTPUser.objects.get(id=user_id)
    user.otp = None
    user.save()
