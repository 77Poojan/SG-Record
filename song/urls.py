from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ArtistAlbumViewSet, ArtistDashboardView, ArtistSongViewSet

router = DefaultRouter()
router.register("songs", ArtistSongViewSet, basename="artist-song")
router.register("albums", ArtistAlbumViewSet, basename="artist-album")

urlpatterns = [
    path("api/v1/artist/", include(router.urls)),
    path(
        "api/v1/artist/dashboard/",
        ArtistDashboardView.as_view(),
        name="artist-dashboard",
    ),
]
