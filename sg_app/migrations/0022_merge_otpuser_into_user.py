from django.db import migrations, models


def merge_otp_users(apps, _schema_editor):
    user_model = apps.get_model("sg_app", "User")
    otp_user_model = apps.get_model("sg_app", "OTPUser")

    for otp_user in otp_user_model.objects.all().iterator():
        user, _created = user_model.objects.get_or_create(
            email=otp_user.email,
            user_type="RECORD_USER",
            defaults={
                "username": otp_user.username,
                "first_name": otp_user.first_name,
                "last_name": otp_user.last_name,
                "password": otp_user.password,
                "email_verified": otp_user.email_verified,
                "otp": otp_user.otp,
                "otp_verified": otp_user.otp_verified,
                "phone_number": otp_user.phone_number,
            },
        )
        if not _created:
            user.username = otp_user.username
            user.first_name = otp_user.first_name
            user.last_name = otp_user.last_name
            user.password = otp_user.password
            user.email_verified = otp_user.email_verified
            user.otp = otp_user.otp
            user.otp_verified = otp_user.otp_verified
            user.phone_number = otp_user.phone_number
            user.save()


def restore_otp_users(apps, _schema_editor):
    user_model = apps.get_model("sg_app", "User")
    otp_user_model = apps.get_model("sg_app", "OTPUser")

    for user in user_model.objects.exclude(phone_number="").iterator():
        otp_user_model.objects.get_or_create(
            email=user.email,
            defaults={
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "password": user.password,
                "email_verified": user.email_verified,
                "otp": user.otp,
                "otp_verified": user.otp_verified,
                "phone_number": user.phone_number,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("sg_app", "0021_alter_otpuser_email"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="otp",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="otp_verified",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="user",
            name="phone_number",
            field=models.TextField(blank=True, default="", max_length=15),
        ),
        migrations.RunPython(merge_otp_users, restore_otp_users),
        migrations.DeleteModel(name="OTPUser"),
    ]
