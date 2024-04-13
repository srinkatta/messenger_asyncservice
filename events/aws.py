import json
from datetime import datetime, timezone
from typing import Dict

import boto3
from botocore.exceptions import ClientError
from loguru import logger

from core import exceptions as core_exceptions
from event_process_service import settings
from events.base import EventQueue


class AwsEventBridgeQueue(EventQueue):
    def __init__(self):
        # Initialize AWS EventBridge client
        self.client = boto3.client(
            "events",
            region_name=settings.EVENT_AWS_REGION,
            aws_access_key_id=settings.EVENT_CONTACT_AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.EVENT_CONTACT_AWS_SECRET_KEY_ID,
        )
        # Initialize SQS client
        self.sqs_client = boto3.client(
            "sqs",
            region_name=settings.EVENT_AWS_REGION,
            aws_access_key_id=settings.EVENT_CONTACT_AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.EVENT_CONTACT_AWS_SECRET_KEY_ID,
        )
        self.queue_url: str = settings.AWS_EVENT_SQS_QUEUE_URL

    def put_event(
        self,
        event: Dict[str, any],
        event_bus_name: str = settings.BATCH_EVENT_BUS_NAME,
    ) -> Dict[str, any]:
        try:
            # Put the event into AWS EventBridge
            fmt = "%Y-%m-%dT%H:%M:%SZ"
            response = self.client.put_events(
                Entries=[
                    {
                        "EventBusName": event_bus_name,
                        "Time": str(datetime.now(tz=timezone.utc).strftime(fmt)),
                        "Source": settings.HIERARCHY_EVENT_AWS_SOURCE,
                        "DetailType": settings.HIERARCHY_EVENT_AWS_DETAIL_TYPE,
                        "Detail": json.dumps(event),
                    }
                ]
            )
            print("Event successfully added to the queue.")
            logger.info("Event successfully added to the queue.")
            if response["FailedEntryCount"] == 0:
                return response
            else:
                print("Error adding event to the queue")
                logger.error("Failed to register event")
                raise core_exceptions.EventRegistrationFailed()
        except Exception as e:
            print("Error adding event to the queue:", e)
            logger.error("Failed to register event")
            raise core_exceptions.EventRegistrationFailed()

    def send_message_to_sqs(self, message: Dict[str, any]) -> Dict[str, any]:
        """
        Send a message to the SQS queue.
        """
        try:
            response = self.sqs_client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=json.dumps(message)
            )
            print("Message successfully sent to SQS queue.")
            logger.info("Message successfully sent to SQS queue.")
            # Receive message
            response_receive = sqs.receive_message(QueueUrl=self.queue_url)
            logger.info(response_receive['Messages'])
            return response
        except ClientError as err:
            error_message = f"Failed to send message to SQS queue: {err}"
            print(error_message)
            logger.error(error_message)
            raise err
