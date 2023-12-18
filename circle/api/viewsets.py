from loguru import logger
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_api_key.permissions import HasAPIKey

from circle import models as circle_models
from circle.api import serializers as circle_serializers
from circle.api import service as circle_service
from circle.api import utils as circle_utils
from event_process_service.services.user import User


class CircleHierarchyTransferAPIView(APIView):
    """
    API view to transfer circle hierarchy.

    This view allows transferring the hierarchy of a circle from the current chief admin to a new user.

    Attributes:
       permission_classes (tuple): The tuple of permission classes for authentication.
       serializer_class (circle_serializers.HierarchyTransferSerializer): The serializer class for hierarchy transfer.
    """

    permission_classes = [
        HasAPIKey,
    ]
    serializer_class = circle_serializers.HierarchyTransferSerializer

    def post(self, request):
        """
        Transfer the circle hierarchy to a new user.

        This method handles the POST request for transferring the circle hierarchy.
        It takes the new user's information from the request data and performs the hierarchy transfer.

        Returns:
            Response: A response indicating the success or failure of the hierarchy transfer.
        """
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        circle_id = serializer.validated_data["circle_id"]
        to_user = serializer.validated_data["to_user"]
        user_service = User()
        user = user_service.details(user_id=to_user)
        if not user:
            logger.error(f"No User exists with the given user_id: {to_user}")
            return Response(
                {
                    "detail": "User matching query does not exists",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            circle = circle_models.Circle.objects.get(id=circle_id)
        except circle_models.Circle.DoesNotExist as exc:
            logger.error(f"{exc}")
            return Response(
                {
                    "detail": f"{exc}",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if circle.parent is None:
            children = circle_utils.get_all_children(circle, include_self=True)
            for child in children:
                circle_service.transfer_hierarchy(child, user)
        else:
            root_parent: circle_models.Circle = circle.get_root()
            children = root_parent.get_family()
            for child in children:
                circle_service.transfer_hierarchy(child, user)

        return Response(
            {"message": "Hierarchy transferred successfully."},
            status=status.HTTP_200_OK,
        )
