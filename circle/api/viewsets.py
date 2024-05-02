import asyncio
import json
import logging
import re
import uuid
from datetime import datetime, timezone

import aiohttp
import boto3
from adrf.views import APIView
from django.db.models import Q
from django.http import JsonResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_api_key.permissions import HasAPIKey

from circle import models as circle_models
from circle.api import serializers as circle_serializers
from circle.api import service as circle_service
from circle.api import utils as circle_utils
from circle.models import Circle
from circle.services import helpers as circle_helpers
from event_process_service import settings
from event_process_service.services.user import User

logger = logging.getLogger("messenger_asyncservice.send_messages")


class CircleHierarchyTransferAPIView(APIView):
    """
    API view to transfer circle hierarchy.

    This view allows transferring the hierarchy of a circle from the current chief admin to a new user.

    Attributes:
       permission_classes (tuple): The tuple of permission classes for authentication.
       serializer_class (circle_serializers.HierarchyTransferSerializer): The serializer class for hierarchy transfer.
    """

    permission_classes = [HasAPIKey]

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


class SendMessageEvent(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            jid = request.data.get("jid")
            circle_id = request.data.get("circle_id")
            type = "groupchat"
            body = request.data.get("body")
            gensis_id = request.data.get("gensis_circle_id")
            subject = request.data.get("subject")
            level = request.data.get("level")
            designation = request.data.get("designation")
            university = request.data.get("university")
            college = request.data.get("college")
            stream = request.data.get("stream")
            specialization = request.data.get("specialization")
            program = request.data.get("program")
            department = request.data.get("department")
            sender_jid = request.data.get("sender_jid")

            event_payload = {
                "jid": jid,
                "circle_id": circle_id,
                "type": type,
                "body": body,
                "gensis_id": gensis_id,
                "subject": subject,
                "level": level,
                "designation": designation,
                "university": university,
                "college": college,
                "stream": stream,
                "specialization": specialization,
                "program": program,
                "sender_jid": sender_jid,
                "department": department,
            }
            print(json.dumps(event_payload))

            client = boto3.client(
                "events",
                region_name=settings.EVENT_AWS_REGION,
                aws_access_key_id=settings.EVENT_CONTACT_AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.EVENT_CONTACT_AWS_SECRET_KEY_ID,
            )
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            response = client.put_events(
                Entries=[
                    {
                        "EventBusName": settings.EVENT_BUS_NAME,
                        "Time": str(datetime.now(tz=timezone.utc).strftime(fmt)),
                        "Source": settings.HIERARCHY_EVENT_AWS_SOURCE,
                        "DetailType": settings.HIERARCHY_EVENT_AWS_DETAIL_TYPE,
                        "Detail": json.dumps(event_payload),  # Convert payload to JSON string
                    }
                ]
            )
            print(response)
            if response["FailedEntryCount"] == 0:
                return Response(
                    {"message": "Event registered successfully"},
                    status=status.HTTP_200_OK,
                )
            else:
                logger.error("Failed to register event")
                return Response(
                    {"error": "Failed to register event"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        except KeyError:
            logger.error("Failed to register event")
            return Response({"error": "Invalid request format"}, status=status.HTTP_400_BAD_REQUEST)


class SendMessageHierarchyCircles(APIView):
    permission_classes = [HasAPIKey]

    async def fetch_circles(
        self,
        genesis_circle_id=None,
        level=None,
        circle_id=None,
        designation=None,
        university=None,
        stream=None,
        program=None,
        specialization=None,
        college=None,
        department=None,
    ):
        print("Fetch Circles")
        try:
            circles_query = Circle.objects.filter(gensis_circle_id=genesis_circle_id).exclude(
                id=circle_id
            )
            if level == "all":
                print("All")
                circles_query = circles_query.filter(gensis_circle_id=genesis_circle_id)
            elif level == "1":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(university="") & Q(university__isnull=False))
                )
            elif level == "2":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(stream="") & Q(stream__isnull=False))
                )
            elif level == "3":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(college="") & Q(college__isnull=False))
                )
            elif level == "4":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(department="") & Q(department__isnull=False))
                )
            elif level == "5":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(program="") & Q(program__isnull=False))
                )
            elif level == "6":
                circles_query = circles_query.filter(
                    Q(gensis_circle_id=genesis_circle_id)
                    & (~Q(specialization="") & Q(specialization__isnull=False))
                )

            # New filters
            if designation:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="designation",
                    field_value=designation,
                )
            if university:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="university",
                    field_value=university,
                )
            if stream:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="stream",
                    field_value=stream,
                )

            if program:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="program",
                    field_value=program,
                )
            if specialization:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="specialization",
                    field_value=specialization,
                )
            if college:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="college",
                    field_value=college,
                )
            if department:
                circles_query = self.__filter_by_field(
                    circles_query=circles_query,
                    field_name="department",
                    field_value=department,
                )

            circles_query.distinct()
            circles = await asyncio.to_thread(list, circles_query)
            print(len(circles))
            return circles
        except Exception as e:
            logger.error("error in Fecthing circles:")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def __filter_by_field(self, circles_query, field_name, field_value):
        if field_value == "all":
            circles_query = circles_query.filter(
                ~Q(**{f"{field_name}": ""}) & Q(**{f"{field_name}__isnull": False})
            )
        else:
            field_values = field_value.split(",")
            queries = [Q(**{f"{field_name}__icontains": value}) for value in field_values]
            combined_query = queries.pop()

            for query in queries:
                combined_query |= query

            circles_query = circles_query.filter(combined_query)
        return circles_query

    def generate_random_string(self):
        generated_uuid = uuid.uuid4()
        uuid_string = str(generated_uuid)
        uuid_32_characters = uuid_string[:32]
        return uuid_32_characters

    def update_xml_attributes(self, xml_string, attribute_updates):
        for attribute, new_value in attribute_updates.items():
            pattern = f"{attribute}='([^']+)'"
            xml_string = re.sub(pattern, f"{attribute}='{new_value}'", xml_string)
        return xml_string

    async def send_message_to_circle(self, session, payload):
        url = "{}{}".format(settings.XMPP_SERVER_URL, "api/send_stanza/")
        try:
            async with session.post(
                url,
                data=json.dumps(payload),
                headers={
                    "content-type": "application/json",
                    "Authorization": settings.XMPP_AUTHORIZATION,
                },
            ) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    print(
                        f"Failed to send message to room {payload['to']}. Status code: {response.status}"
                    )
        except aiohttp.ClientError as e:
            logger.error(f"Error sending message: {e}")
            print(f"Error sending message: {e}")

    async def process_messages(self, request):
        print("Event payload")
        print(request.data)
        try:
            # body = request.data.get('detail').get('body')
            gensis_id = request.data.get("detail").get("gensis_id")
            level = request.data.get("detail").get("level")
            sender = request.data.get("detail").get("jid")
            # to = request.data.get('detail').get('to')
            circle_id = request.data.get("detail").get("circle_id")
            subject = request.data.get("detail").get("subject")
            subject = subject.replace('"', "'").replace('\\"', "'")
            designation = request.data.get("detail").get("designation")
            university = request.data.get("detail").get("university")
            college = request.data.get("detail").get("college")
            stream = request.data.get("detail").get("stream")
            specialization = request.data.get("detail").get("specialization")
            program = request.data.get("detail").get("program")
            sender_jid = request.data.get("detail").get("sender_jid")
            department = request.data.get("detail").get("department")

            circles = await self.fetch_circles(
                genesis_circle_id=gensis_id,
                level=level,
                circle_id=circle_id,
                designation=designation,
                university=university,
                stream=stream,
                college=college,
                specialization=specialization,
                program=program,
                department=department,
            )
            logger.info("calling fetch_circles")

            async with aiohttp.ClientSession() as session:
                total_circles = len(circles)
                batch_size = 1000  # Set your desired batch size here
                start_index = 0
                batch_number = 0  # Initialize batch_number

                while start_index < total_circles:
                    end_index = start_index + batch_size
                    current_batch = circles[start_index:end_index]
                    current_batch = list(set(current_batch))

                    batch_number += 1
                    logger.info(
                        f"Processing batch {batch_number}/{(total_circles // batch_size) + 1}"
                    )
                    print(f"Processing batch {batch_number}/{(total_circles // batch_size) + 1}")

                    tasks = []
                    for circle in current_batch:
                        generate_id = self.generate_random_string()
                        circle_room_id = str(circle.room_id) + settings.CIRCLE_TO_ADDRESS
                        updated_keys = {"to": circle_room_id, "id": generate_id}
                        updated_subject = self.update_xml_attributes(subject, updated_keys)
                        logger.info("update to and id keys")
                        payload = {
                            "stanza": updated_subject,
                            "from": sender,
                            "to": circle_room_id,
                            # "type": type,
                            # "body": body
                        }
                        tasks.append(self.send_message_to_circle(session, payload))
                        logger.info("async tasks appending")

                    await asyncio.gather(*tasks)
                    logger.info(f"Finished processing batch {batch_number}")
                    print(f"Finished processing batch {batch_number}")

                    start_index = end_index
            try:
                if sender_jid is not None and sender_jid != "":
                    user_service = User()
                    user_details = user_service.details(user_jid=sender_jid)
                    if user_details.get("fcm_token"):
                        circle_helpers.send_push_notification(fcm_token=user_details["fcm_token"])
            except Exception as exc:
                print(str(exc))
                pass
            return JsonResponse(
                {"message": "Messages sent successfully"}, status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    async def post(self, request):
        try:
            import time

            start_time = time.time()
            print(f"Start time: {start_time} seconds")
            await self.process_messages(request)
            end_time = time.time()
            execution_time = end_time - start_time
            print(f"API execution time: {execution_time} seconds")
            return JsonResponse({"success": "success"}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"calling process_message: {e}")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
