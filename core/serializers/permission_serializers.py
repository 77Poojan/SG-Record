from rest_framework import serializers
from django.contrib.auth.models import Permission


class PermissionSerializer(serializers.ModelSerializer):
    """
    Serializers class for Permission model
    """
    class Meta:
        model = Permission
        fields = (
            'id',
            'name',
            'codename'
        )
