"""Serializers for artist song and album APIs."""

from rest_framework import serializers

from .models import Album, AudioRendition, Song
from .services import validate_audio_upload


class AudioRenditionSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = AudioRendition
        fields = ("uuid", "quality", "format", "size_bytes", "url")

    def get_url(self, obj):
        request = self.context.get("request")
        if not obj.file:
            return None
        url = obj.file.url
        return request.build_absolute_uri(url) if request else url


class SongSerializer(serializers.ModelSerializer):
    renditions = AudioRenditionSerializer(many=True, read_only=True)

    class Meta:
        model = Song
        fields = (
            "uuid",
            "title",
            "genre",
            "album",
            "is_published",
            "published_at",
            "processing_status",
            "processing_error",
            "processing_attempts",
            "processing_started_at",
            "processing_finished_at",
            "duration_seconds",
            "play_count",
            "song_rating",
            "song_verified",
            "renditions",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "uuid",
            "is_published",
            "published_at",
            "processing_status",
            "processing_error",
            "processing_attempts",
            "processing_started_at",
            "processing_finished_at",
            "duration_seconds",
            "play_count",
            "song_verified",
            "renditions",
            "created_at",
            "updated_at",
        )

    def validate_album(self, album):
        if album is not None and album.artist_id != self.context["request"].user.id:
            raise serializers.ValidationError("Album does not belong to this artist.")
        return album


class AudioUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, uploaded_file):
        validate_audio_upload(uploaded_file)
        return uploaded_file


class AlbumSerializer(serializers.ModelSerializer):
    song_count = serializers.IntegerField(source="songs.count", read_only=True)

    class Meta:
        model = Album
        fields = (
            "uuid",
            "title",
            "description",
            "release_date",
            "cover_image",
            "song_count",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("uuid", "song_count", "created_at", "updated_at")
