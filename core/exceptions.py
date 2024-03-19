from rest_framework import status
from rest_framework.exceptions import APIException


class EventRegistrationFailed(APIException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = "Failed to register event"
    default_code = "registration_failed"
