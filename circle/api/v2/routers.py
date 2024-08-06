from django.urls import include, path
from rest_framework import routers

from circle.api.v2 import viewsets

router = routers.SimpleRouter()

urlpatterns = [
    path(r"circle/", include(router.urls)),
    path("external_request/", viewsets.ExternalRequestView.as_view(), name="external_request"),
    path(
        r"send_messages/",
        viewsets.SendMessageHierarchyCircles.as_view(),
        name="v2-message_sending",
    ),
    path(
        r"process_batch_message/",
        viewsets.SendMessageEventBatchViewSet.as_view(),
        name="v2-process-batch-message",
    ),
]
