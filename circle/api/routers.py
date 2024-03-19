from django.urls import include, path
from rest_framework import routers

from circle.api.v2 import routers as circle_v2_routers
from circle.api.viewsets import (
    CircleHierarchyTransferAPIView,
    SendMessageEvent,
    SendMessageHierarchyCircles,
)

router = routers.SimpleRouter()

urlpatterns = [
    path(r"circle/", include(router.urls)),
    path(
        r"circle/hierarchy/transfer/",
        CircleHierarchyTransferAPIView.as_view(),
        name="circle-hierarchy-transfer",
    ),
    path(r"message_event/", SendMessageEvent.as_view(), name="message_processing"),
    path(r"send_messages/", SendMessageHierarchyCircles.as_view(), name="message_sending"),
    path(r"v2/", include(circle_v2_routers.urlpatterns)),
]
