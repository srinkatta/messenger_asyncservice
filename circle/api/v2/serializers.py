from urllib.parse import urlparse

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from common.prevent_ssrf import PreventSSRF


class BatchEventProcessSerializer(serializers.Serializer):
    circles = serializers.ListField(required=True)
    subject = serializers.CharField(required=True, allow_null=False, allow_blank=False)
    sender = serializers.CharField(required=True, allow_null=False, allow_blank=False)


class ExternalRequestSerializer(serializers.Serializer):
    """
    Serializer class to validate external request
    """

    url = serializers.URLField(required=True)

    def validate_url(self, url):
        if not PreventSSRF.is_valid_url(url):
            raise ValidationError("Invalid URL")

        parsed_uri = urlparse(url)
        hostname = parsed_uri.hostname

        if not PreventSSRF.is_host_allowed(hostname):
            raise ValidationError("Host is not allowed")

        return url
