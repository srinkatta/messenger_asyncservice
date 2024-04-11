from rest_framework import serializers


class BatchEventProcessSerializer(serializers.Serializer):
    rooms = serializers.ListField(required=True)
    stanza = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    # muc_domain = serializers.CharField(required=True, allow_null=False, allow_blank=False)
