from django.urls import path

from .views import ArtistSongList


urlpatterns = [
    path("song/song-list/", ArtistSongList.as_view(), name="artist-song-list"),
]
