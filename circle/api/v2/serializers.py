from rest_framework import serializers


class BatchEventProcessSerializer(serializers.Serializer):
    circles = serializers.ListField(required=True)
    subject = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    sender = serializers.CharField(required=True, allow_null=False, allow_blank=False)
