from django.urls import include, path
from rest_framework import routers

from circle.api.viewsets import CircleHierarchyTransferAPIView

router = routers.SimpleRouter()

urlpatterns = [
    path(r"circle/", include(router.urls)),
    path(
        r"circle/hierarchy/transfer/",
        CircleHierarchyTransferAPIView.as_view(),
        name="circle-hierarchy-transfer",
    ),
]
