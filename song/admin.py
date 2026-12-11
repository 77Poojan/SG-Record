from django.contrib import admin

from .models import Artist, Song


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


admin.site.register(Artist)
admin.site.register(Song, SongAdmin)
