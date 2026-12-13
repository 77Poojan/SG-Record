from oauth2_provider.models import Application
from rest_framework import serializers


class SGApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = "__all__"


class SGApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = "__all__"


class SGApplicationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = "__all__"