from loguru import logger
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_api_key.permissions import HasAPIKey
from rest_framework import permissions
from circle.models import Circle
from circle import models as circle_models
from circle.api import serializers as circle_serializers
from circle.api import service as circle_service
from circle.api import utils as circle_utils
from event_process_service.services.user import User
import asyncio 
import aiohttp
import boto3
from dotenv import load_dotenv
import os
import json
from datetime import datetime, timezone
from event_process_service import settings
from django.http import JsonResponse
from .utils import make_request
import xml.etree.ElementTree as ET
import random
import string
import re
import requests
from django.db.models import Q
from adrf.views import APIView
from asgiref.sync import sync_to_async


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
    permission_classes = [HasAPIKey]
    
    def post(self, request):
        try:
            jid = request.data['jid']
            circle_id = request.data['circle_id']
            type = 'groupchat'
            body = request.data['body']
            gensis_id = request.data['gensis_circle_id']
            subject = request.data['subject']
            level = request.data['level']

            event_payload = {
                'jid' : jid,
                'circle_id' : circle_id,
                'type' : type,
                'body' : body,
                'gensis_id' : gensis_id,
                'subject' : subject,
                'level' : level
            }
            print(json.dumps(event_payload))

            client = boto3.client('events',
                                 region_name = settings.EVENT_AWS_REGION,
                                 aws_access_key_id=settings.EVENT_CONTACT_AWS_ACCESS_KEY_ID,
                                 aws_secret_access_key= settings.EVENT_CONTACT_AWS_SECRET_KEY_ID

                                  )
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            print(settings.EVENT_BUS_NAME)
            print(settings.HIERARCHY_EVENT_AWS_SOURCE)
            print(settings.HIERARCHY_EVENT_AWS_DETAIL_TYPE)
            response = client.put_events(
                Entries=[
                    {
                        "EventBusName": settings.EVENT_BUS_NAME,
                        "Time": str(datetime.now(tz=timezone.utc).strftime(fmt)),
                        'Source': settings.HIERARCHY_EVENT_AWS_SOURCE,
                        'DetailType': settings.HIERARCHY_EVENT_AWS_DETAIL_TYPE,
                        'Detail': json.dumps(event_payload)  # Convert payload to JSON string
                    }
                ]
            )
            print(response)
            if response['FailedEntryCount'] == 0:
                return Response({'message': 'Event registered successfully'}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Failed to register event'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except KeyError:
            return Response({'error': 'Invalid request format'}, status=status.HTTP_400_BAD_REQUEST)


class SendMessage_hierarchy_sync(APIView):
    permission_classes = [permissions.AllowAny]

    def fetch_circles(self, genesis_circle_id=None, level=None,circle=None):

        circles_query = Circle.objects.filter(gensis_circle_id = genesis_circle_id).exclude(id= circle)

        if level == 'all':
            circles_query = circles_query.filter(gensis_circle_id=genesis_circle_id)
        elif level == '1':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(university='') & Q(university__isnull=False)))
        elif level == '2':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(stream='') & Q(stream__isnull=False)))
        elif level == '3':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(college='') & Q(college__isnull=False)))
        elif level == '4':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(department='') & Q(department__isnull=False)))
        elif level == '5':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(program='') & Q(program__isnull=False)))
        elif level == '6':
            circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(specialization='') & Q(specialization__isnull=False)))

        circles = circles_query
        return circles_query
    
    def generate_random_string(self, length):
        characters = string.ascii_letters + string.digits
        return ''.join(random.choice(characters) for _ in range(length))
    
    def update_xml_attributes(self, xml_string, attribute_updates):
        for attribute, new_value in attribute_updates.items():
            pattern = f"{attribute}='([^']+)'"
            xml_string = re.sub(pattern, f"{attribute}='{new_value}'", xml_string)
        return xml_string

    def send_message_to_circle(self, payload):
        url = "{}{}".format(settings.XMPP_SERVER_URL, "api/send_message/")
        method = 'POST'
        params = {}
        result = make_request(url, "POST", data=payload)

    def process_messages(self, request):
        try:
            body = request.data.get('body')
            gensis_id = request.data.get('gensis_circle_id')
            level = request.data.get('level')
            sender = request.data.get('jid')
            to = request.data.get('to')
            circle = request.data.get('circle_id')
            type = 'groupchat'
            subject = request.data.get('subject')
            print(request.data.get('detail').get('jid'))
            print(gensis_id = request.data.get('gensis_circle_id'))
            print(request.data.get('level'))
            print(request.data.get('jid'))
            print(request.data.get('to'))
            print(request.data.get('circle_id'))
            print(request.data.get('subject'))
            print(gensis_id)
            print(circle)
            print(level)
            circles =  self.fetch_circles(gensis_id,level,circle)
            for circle in circles:
                generate_id = self.generate_random_string(6)
                circle_room_id = str(circle.room_id)+settings.CIRCLE_TO_ADDRESS
                id = generate_id
                updated_keys = {
                    'to':circle_room_id,
                    'id':id
                }
                updated_subject = self.update_xml_attributes(subject, updated_keys)

                payload = {
                    "subject":updated_subject,
                    "from": sender,
                    "to": circle_room_id,
                    "type": type,
                    "body": body
                }
                self.send_message_to_circle(payload)

            return {'message': 'Messages sent successfully'}
        except Exception as e:
            return {'error': str(e)}

    def post(self, request):
        try:
            result = self.process_messages(request)
            return JsonResponse(result, status=status.HTTP_200_OK)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SendMessageHierarchyCircles(APIView):

    permission_classes = [HasAPIKey]

    async def fetch_circles(self, genesis_circle_id=None, level=None,circle_id=None):
        print("Fetch Circles")
        try:
            circles_query = Circle.objects.filter(gensis_circle_id = genesis_circle_id).exclude(id= circle_id)
            if level == 'all':
                print('All')
                circles_query = circles_query.filter(gensis_circle_id=genesis_circle_id)
            elif level == '1':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(university='') & Q(university__isnull=False)))
            elif level == '2':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(stream='') & Q(stream__isnull=False)))
            elif level == '3':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(college='') & Q(college__isnull=False)))
            elif level == '4':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(department='') & Q(department__isnull=False)))
            elif level == '5':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(program='') & Q(program__isnull=False)))
            elif level == '6':
                circles_query = circles_query.filter(Q(gensis_circle_id=genesis_circle_id) & (~Q(specialization='') & Q(specialization__isnull=False)))
            circles = await asyncio.to_thread(list, circles_query)
            print(len(circles))
            return circles
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    def generate_random_string(self, length):
        characters = string.ascii_letters + string.digits
        return ''.join(random.choice(characters) for _ in range(length))

    def update_xml_attributes(self, xml_string, attribute_updates):
        for attribute, new_value in attribute_updates.items():
            pattern = f"{attribute}='([^']+)'"
            xml_string = re.sub(pattern, f"{attribute}='{new_value}'", xml_string)
        return xml_string

    async def send_message_to_circle(self,session, payload):
        url = "{}{}".format(settings.XMPP_SERVER_URL, "api/send_message/")
        print(url)
        print(settings.XMPP_AUTHORIZATION)
        print(json.dumps(payload))
        try:
            async with session.post(url, data=json.dumps(payload), headers={"content-type": "application/json","Authorization": settings.XMPP_AUTHORIZATION}) as response:
                if response.status == 200:
                    print(response.text())
                    return await response.text()
                else:
                    print(f"Failed to send message to room {payload['to']}. Status code: {response.status}")
        except aiohttp.ClientError as e:
            print(f"Error sending message: {e}")

    async def process_messages(self, request):
        try:
            body = request.data.get('detail').get('jid')
            gensis_id = request.data.get('detail').get('gensis_id')
            level = request.data.get('detail').get('level')
            sender = request.data.get('detail').get('jid')
            to = request.data.get('detail').get('to')
            circle_id = request.data.get('detail').get('circle_id')
            type = 'groupchat'
            subject = request.data.get('detail').get('subject')
            print(request.data)
            print(request.data.get('detail').get('jid'))
            print(request.data.get('detail').get('gensis_id'))
            print(request.data.get('detail').get('level'))
            print(request.data.get('detail').get('to'))
            print(request.data.get('detail').get('circle_id'))
            print(request.data.get('detail').get('subject'))
            circles =  await self.fetch_circles(gensis_id,level,circle_id)
            async with aiohttp.ClientSession() as session:
                tasks = []
                for circle in circles:
                    generate_id = self.generate_random_string(6)
                    circle_room_id = str(circle.room_id)+settings.CIRCLE_TO_ADDRESS
                    id = generate_id
                    updated_keys = {
                        'to':circle_room_id,
                        'id':id
                    }
                    updated_subject = self.update_xml_attributes(subject, updated_keys)

                    payload = {
                        "subject":updated_subject,
                        "from": sender,
                        "to": circle_room_id,
                        "type": type,
                        "body": body
                    }
                    print(payload)
                    tasks.append(self.send_message_to_circle(session,payload))
                await asyncio.gather(*tasks)
            return JsonResponse({'message': 'Messages sent successfully'}, status=status.HTTP_200_OK)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    async def post(self, request):
        try:
            await self.process_messages(request)
            return JsonResponse({'success':'success'}, status=status.HTTP_200_OK)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
