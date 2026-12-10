# serializers.py
from rest_framework import serializers


class PaymentIntentSerializer(serializers.Serializer):
    amount = serializers.IntegerField()  # Amount in cents (e.g., $50 = 5000)
    currency = serializers.CharField(max_length=3, default="usd")
