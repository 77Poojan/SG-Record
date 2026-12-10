from rest_framework import serializers

from ..models import Song, User, UserTypeChoices
from .user_serializers import ArtistUserListSerializer


class CustomFileField(serializers.FileField):
    def to_internal_value(self, data):
        if data == "":
            return None
        return super().to_internal_value(data)


class SongListSerializer(serializers.Serializer):
    title = serializers.CharField(required=False)
    song_file = serializers.CharField(required=False)
    song_rating = serializers.DecimalField(
        decimal_places=2, max_digits=9, required=False
    )
    created_by_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=UserTypeChoices.ARTIST), required=False
    )
    artist = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(user_type=UserTypeChoices.ARTIST), required=False
    )
    limit = serializers.IntegerField(required=False)
    offset = serializers.IntegerField(min_value=0, required=False)
    user_detail = serializers.SerializerMethodField()

    class Meta:
        model = Song
        fields = "__all__"

    def get_user_detail(self, obj):
        if obj.get("created_by_id"):
            return ArtistUserListSerializer(obj.get("created_by_id")).data
