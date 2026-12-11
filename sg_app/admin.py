from django.contrib import admin

# Register your models here.
from sg_app.models import OTPUser, User


# Register your models here.
class UserAdmin(admin.ModelAdmin):
    list_display_links = (
        "id",
        "email",
    )
    list_editable = ("user_verified",)
    list_display = (
        "id",
        "username",
        "email",
        "user_type",
        "user_verified",
        "user_rating",
    )
    list_filter = (
        "id",
        "username",
        "email",
        "user_type",
        "user_verified",
    )
    search_fields = ("email__icontains",)


admin.site.register(User, UserAdmin)
admin.site.register(OTPUser)
