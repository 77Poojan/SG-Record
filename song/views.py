"""Views for song listing APIs."""

from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response

from core.pagination import DetailPagination
from core.permissions import IsLoggedInUserOrAdminOrCreatedBy

from .models import Song
from .serializers import SongListSerializer


class ArtistSongList(generics.ListAPIView):
    """List an artist's songs with optional rating and pagination filters."""

    permission_classes = (IsLoggedInUserOrAdminOrCreatedBy,)
    serializer_class = SongListSerializer
    queryset = Song.objects.all()
    pagination_class = DetailPagination

    def process_data(self, request, serializer):
        """Validate song-list filters and return a paginated result."""
        serializer.is_valid(raise_exception=True)
        artist = serializer.validated_data.get("artist")
        song_rating = serializer.validated_data.get("song_rating")
        filters = Q(created_by=artist)

        if song_rating is not None:
            filters &= Q(song_rating=song_rating)

        limit = serializer.validated_data.get("limit")
        offset = serializer.validated_data.get("offset", 0)
        if limit is None or limit <= 0:
            limit = self.pagination_class.default_limit
        limit = min(limit, self.pagination_class.max_limit)

        result = Song.objects.filter(filters).values().order_by("-created_at")
        if offset < 0:
            paginate_result = result
        else:
            paginate_result = result[offset : limit + offset]

        result_serializer = SongListSerializer(
            data=list(paginate_result),
            many=True,
        )
        result_serializer.is_valid(raise_exception=True)
        return Response(
            {"total_count": result.count(), "data": result_serializer.data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        """Filter songs using values supplied in the request body."""
        serializer = SongListSerializer(data=request.data)
        return self.process_data(request, serializer)

    def get(self, request):
        """Filter songs using query parameters."""
        serializer = self.serializer_class(data=request.query_params)
        return self.process_data(request, serializer)