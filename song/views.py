"""Artist song and album REST API views."""

from django.db.models import Count, Sum
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from user.models import UserTypeChoices

from .models import Album, Song
from .serializers import AlbumSerializer, AudioUploadSerializer, SongSerializer
from .tasks import process_song_audio


class ArtistSongViewSet(viewsets.ModelViewSet):
    serializer_class = SongSerializer
    lookup_field = "uuid"
    permission_classes = (IsAuthenticated,)
    filter_backends = (
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    )
    filterset_fields = ("album", "genre", "is_published", "processing_status")
    search_fields = ("title",)
    ordering_fields = ("created_at", "play_count", "song_rating")
    ordering = ("-created_at",)

    def get_queryset(self):
        user = self.request.user
        queryset = Song.objects.select_related("album").prefetch_related("renditions")
        if user.is_superuser or user.user_type == UserTypeChoices.ADMIN:
            return queryset
        return queryset.filter(created_by=user)

    def perform_create(self, serializer):
        if (
            self.request.user.user_type
            not in (
                UserTypeChoices.ARTIST,
                UserTypeChoices.ADMIN,
            )
            and not self.request.user.is_superuser
        ):
            raise PermissionDenied("Only artists and administrators can manage songs.")
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save()

    @action(detail=True, methods=["post"], url_path="upload")
    def upload(self, request, uuid=None):
        song = self.get_object()
        uploaded = AudioUploadSerializer(data=request.data)
        uploaded.is_valid(raise_exception=True)
        song.original_audio = uploaded.validated_data["file"]
        song.processing_status = Song.ProcessingStatus.PENDING
        song.processing_error = ""
        song.is_published = False
        song.save(
            update_fields=[
                "original_audio",
                "processing_status",
                "processing_error",
                "is_published",
            ]
        )

        if song.processing_status != Song.ProcessingStatus.PROCESSING:
            process_song_audio.apply_async(args=(str(song.uuid),))
        return Response(
            {"uuid": str(song.uuid), "processing_status": song.processing_status},
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=["get"], url_path="processing-status")
    def processing_status(self, request, uuid=None):
        song = self.get_object()
        return Response(
            {
                "uuid": str(song.uuid),
                "processing_status": song.processing_status,
                "processing_error": song.processing_error,
                "processing_attempts": song.processing_attempts,
                "renditions": [
                    {
                        "quality": rendition.quality,
                        "format": rendition.format,
                        "size_bytes": rendition.size_bytes,
                    }
                    for rendition in song.renditions.all()
                ],
            }
        )

    @action(detail=True, methods=["post"], url_path="retry-processing")
    def retry_processing(self, request, uuid=None):
        song = self.get_object()
        if not song.original_audio:
            raise ValidationError({"detail": "No audio file is available to process."})
        if song.processing_status == Song.ProcessingStatus.PROCESSING:
            return Response(
                {"detail": "Processing is already in progress."},
                status=status.HTTP_409_CONFLICT,
            )
        song.processing_status = Song.ProcessingStatus.PENDING
        song.processing_error = ""
        song.save(update_fields=["processing_status", "processing_error"])
        process_song_audio.apply_async(args=(str(song.uuid),))
        return Response(
            {
                "uuid": str(song.uuid),
                "processing_status": song.processing_status,
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=True, methods=["post"])
    def publish(self, request, uuid=None):
        song = self.get_object()
        if song.processing_status != Song.ProcessingStatus.READY:
            raise ValidationError(
                {
                    "detail": (
                        "Only songs with READY processing status can be published."
                    )
                }
            )
        if not song.renditions.exists():
            raise ValidationError(
                {"detail": "No processed audio renditions are available."}
            )
        song.is_published = True
        song.published_at = timezone.now()
        song.save(update_fields=["is_published", "published_at"])
        return Response(SongSerializer(song, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="unpublish")
    def unpublish(self, request, uuid=None):
        song = self.get_object()
        song.is_published = False
        song.published_at = None
        song.save(update_fields=["is_published", "published_at"])
        return Response(SongSerializer(song, context={"request": request}).data)


class ArtistAlbumViewSet(viewsets.ModelViewSet):
    serializer_class = AlbumSerializer
    lookup_field = "uuid"
    permission_classes = (IsAuthenticated,)
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("title",)
    ordering_fields = ("created_at", "release_date")
    ordering = ("-created_at",)

    def get_queryset(self):
        user = self.request.user
        queryset = Album.objects.annotate(song_count=Count("songs"))
        if user.is_superuser or user.user_type == UserTypeChoices.ADMIN:
            return queryset
        return queryset.filter(artist=user)

    def perform_create(self, serializer):
        if (
            self.request.user.user_type
            not in (
                UserTypeChoices.ARTIST,
                UserTypeChoices.ADMIN,
            )
            and not self.request.user.is_superuser
        ):
            raise PermissionDenied("Only artists and administrators can manage albums.")
        serializer.save(artist=self.request.user)

    @action(detail=True, methods=["post"], url_path="songs")
    def add_song(self, request, uuid=None):
        album = self.get_object()
        song_uuid = request.data.get("song_uuid")
        if not song_uuid:
            raise ValidationError({"song_uuid": "This field is required."})
        try:
            song = Song.objects.get(uuid=song_uuid)
        except Song.DoesNotExist:
            raise ValidationError({"song_uuid": "Song not found."})
        if (
            song.created_by_id != request.user.id
            and not request.user.is_superuser
            and request.user.user_type != UserTypeChoices.ADMIN
        ):
            raise PermissionDenied("You can only add your own songs.")
        song.album = album
        song.save(update_fields=["album"])
        return Response(
            SongSerializer(song, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["delete"], url_path=r"songs/(?P<song_uuid>[^/.]+)")
    def remove_song(self, request, uuid=None, song_uuid=None):
        album = self.get_object()
        try:
            song = Song.objects.get(uuid=song_uuid, album=album)
        except Song.DoesNotExist:
            raise ValidationError({"detail": "Song is not in this album."})
        if (
            song.created_by_id != request.user.id
            and not request.user.is_superuser
            and request.user.user_type != UserTypeChoices.ADMIN
        ):
            raise PermissionDenied("You can only remove your own songs.")
        song.album = None
        song.save(update_fields=["album"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class ArtistDashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        songs = Song.objects.all()
        if (
            not request.user.is_superuser
            and request.user.user_type != UserTypeChoices.ADMIN
        ):
            songs = songs.filter(created_by=request.user)
        return Response(
            {
                "total_songs": songs.count(),
                "published_songs": songs.filter(is_published=True).count(),
                "unpublished_songs": songs.filter(is_published=False).count(),
                "processing_songs": songs.filter(
                    processing_status=Song.ProcessingStatus.PROCESSING
                ).count(),
                "failed_songs": songs.filter(
                    processing_status=Song.ProcessingStatus.FAILED
                ).count(),
                "total_plays": songs.aggregate(total=Sum("play_count"))["total"] or 0,
            }
        )
