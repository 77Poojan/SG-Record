from rest_framework import serializers

from ..models import User


class UserDetailSerializer(serializers.ModelSerializer):
    """
    Serializer class for user detail with minimal information
    """

    class Meta:
        model = User
        fields = "__all__"
