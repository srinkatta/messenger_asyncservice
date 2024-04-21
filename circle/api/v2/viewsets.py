import asyncio
import json
import logging
import re
import time
import uuid
from typing import Any, Dict, List, Optional

import aiohttp
from adrf.views import APIView
from django.db.models import Q, QuerySet
from django.http import JsonResponse
from rest_framework import status
from rest_framework_api_key.permissions import HasAPIKey

from circle.api.v2 import serializers as circle_serializers
from circle.models import Circle
from event_process_service import settings
from events.aws import AwsEventBridgeQueue

logger = logging.getLogger("messenger_asyncservice.send_messages")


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

            circles_query = circles_query.order_by("level")
            # Retrieve distinct room IDs
            circles = await asyncio.to_thread(
                list,
                circles_query.distinct("room_id").values_list("room_id", flat=True)
            )
            print(len(circles))
            # Convert UUID objects to strings
            circles = [str(circle) for circle in circles]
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

    async def process_messages(self, request):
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

            message_group_id = self.generate_random_string()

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
            total_circles = len(circles)
            batch_size = 1000  # Set your desired batch size here
            start_index = 0
            batch_number = 0  # Initialize batch_number

            while start_index < total_circles:
                end_index = start_index + batch_size
                current_batch = circles[start_index:end_index]
                current_batch = list(set(current_batch))

                logger.info(f"Processing batch {batch_number}/{(total_circles // batch_size) + 1}")
                logger.info(f"2nd API Batch number: {batch_number}, Initial room: {current_batch[0]}, Last room: {current_batch[-1]}")
                print(f"Processing batch {batch_number}/{(total_circles // batch_size) + 1}")
                print(f"2nd API Batch number: {batch_number}, Initial room: {current_batch[0]}, Last room: {current_batch[-1]}")

                # Use AWS Event Bridge to register event
                event_payload: Dict[str, Any] = {
                    "batch": batch_number,
                    "circle_room_ids": current_batch,
                    "subject": subject,
                    "sender": sender,
                    "sender_jid": sender_jid,
                }

                event_queue = AwsEventBridgeQueue()
                event_queue.send_message_to_sqs(
                    group_id=message_group_id,
                    message=event_payload
                )
                print(f"Batch {batch_number} Event successfully added to the queue.")
                logger.info(f"Batch {batch_number} Event successfully added to the queue.")
                batch_number += 1

                start_index = end_index
            # try:
            #     if sender_jid is not None and sender_jid != "":
            #         user_service = User()
            #         user_details = user_service.details(user_jid=sender_jid)
            #         if user_details.get("fcm_token"):
            #             circle_helpers.send_push_notification(fcm_token=user_details["fcm_token"])
            # except Exception as exc:
            #     print(str(exc))
            #     pass
            return JsonResponse(
                {"message": "Messages sent successfully"}, status=status.HTTP_200_OK
            )
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    async def post(self, request):
        print(f"Process message sending-2rd API request payload:{request.data}")
        try:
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


class SendMessageEventBatchViewSet(APIView):
    permission_classes = [HasAPIKey]

    async def post(self, request):
        try:
            start_time = time.time()
            print(f"Process message sending-3rd API request payload:{request.data}")
            print(f"Start time: {start_time} seconds")

            # Extract data from the request
            detail = request.data
            circle_room_ids: List[str] = detail.get("circle_room_ids", [])
            subject: str = detail.get("subject", "")
            sender: str = detail.get("sender", "")
            batch_number: str = detail.get("batch", "")
            # TODO: use sender_jid from payload when needed

            # Create batch event payload
            batch_event_payload: Dict[str, Any] = {
                # "muc_domain": f"conference.{settings.XMPP_HOST}",
                "rooms": circle_room_ids,
                "stanza": subject,
            }
            print(f"3rd API batch {batch_number}: Initial room: {circle_room_ids[0]}, Last room: {circle_room_ids[-1]}")

            # Validate the input
            serializer = circle_serializers.BatchEventProcessSerializer(data=batch_event_payload)
            serializer.is_valid(raise_exception=True)
            print("serializer validation completed")

            # Process batch
            await self.process_batch(
                payload=batch_event_payload,
                sender=sender,
            )
            end_time = time.time()
            execution_time = end_time - start_time
            print(f"API execution time: {execution_time} seconds")
            return JsonResponse({"success": "success"}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"calling process_message: {e}")
            return JsonResponse({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    async def process_batch(
        self,
        payload: Dict[str, Any],
        sender: str,
    ):
        print("entered process batch of 3rd api")
        # Split and get the sender value from payload
        print(f"payload: {payload}")
        if ":" in sender:
            payload["from"] = sender.split(":")[1]
        else:
            payload["from"] = sender
        print(f"payload after adding form key: {payload}")
        async with aiohttp.ClientSession() as session:
            # send batch message to circle rooms
            await self.send_batch_message_to_circle(session, payload)

    async def send_batch_message_to_circle(self, session: aiohttp.ClientSession, payload: Dict[str, Any]) -> Optional[str]:
        print("triggering batch stanza api")
        url: str = "{}{}".format(settings.XMPP_MESSAGE_SENDING_URL, "api/batch_stanza/")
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
                        f"Failed to send messages to batch stanza. Status code: {response.status}"
                    )
        except aiohttp.ClientError as e:
            logger.error(f"Error sending message: {e}")
            print(f"Error sending message: {e}")

    def generate_random_string(self):
        generated_uuid = uuid.uuid4()
        uuid_string = str(generated_uuid)
        uuid_32_characters = uuid_string[:32]
        return uuid_32_characters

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

    def update_xml_attributes(self, xml_string, attribute_updates):
        for attribute, new_value in attribute_updates.items():
            pattern = f"{attribute}='([^']+)'"
            xml_string = re.sub(pattern, f"{attribute}='{new_value}'", xml_string)
        return xml_string

