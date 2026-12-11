"""Serializers for song listing APIs."""

from rest_framework import serializers

from sg_app.models import User, UserTypeChoices
from sg_app.serializers.user_serializers import ArtistUserListSerializer

from .models import Song


class CustomFileField(serializers.FileField):
    """Convert empty file values to null before file-field validation."""

    def to_internal_value(self, data):
        if data == "":
            return None
        return super().to_internal_value(data)


class SongListSerializer(serializers.Serializer):
    """Validate filters and serialize song-list results."""

    title = serializers.CharField(required=False)
    song_file = serializers.CharField(required=False)
    song_rating = serializers.DecimalField(
        decimal_places=2,
        max_digits=9,
        required=False,
    )
    created_by_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=UserTypeChoices.ARTIST),
        required=False,
    )
    artist = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=UserTypeChoices.ARTIST),
        required=False,
    )
    limit = serializers.IntegerField(required=False)
    offset = serializers.IntegerField(min_value=0, required=False)
    user_detail = serializers.SerializerMethodField()

    class Meta:
        model = Song
        fields = "__all__"

    def get_user_detail(self, obj):
        """Return the public artist details for a song's creator."""
        if obj.get("created_by_id"):
            return ArtistUserListSerializer(obj.get("created_by_id")).data
