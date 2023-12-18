from rest_framework import serializers


class HierarchyTransferSerializer(serializers.Serializer):
    to_user = serializers.CharField(required=True)
    circle_id = serializers.CharField(required=True)
