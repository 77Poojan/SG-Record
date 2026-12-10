from django.contrib import admin

# Register your models here.
from sg_app.models import Artist, OTPUser, Song, User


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


class SongAdmin(admin.ModelAdmin):
    list_display_links = (
        "id",
        "title",
    )
    list_editable = ("song_verified",)
    list_display = (
        "id",
        "title",
        "song_verified",
        "song_rating",
    )
    list_filter = (
        "id",
        "title",
        "song_verified",
    )


admin.site.register(User, UserAdmin)
admin.site.register(Artist)
admin.site.register(Song, SongAdmin)
admin.site.register(OTPUser)
