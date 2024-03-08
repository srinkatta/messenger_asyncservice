from pyfcm import FCMNotification

from event_process_service import settings


def send_push_notification(
    fcm_token: str,
):
    try:
        push_service = FCMNotification(api_key=settings.FCM_API_KEY)

        title = "APSCHE Messenger"
        message = "Message has been successfully published to Hierachy Circles"
        data_message = {
            "notification": {
                "title": title,
                "body": message,
                "sound": "default",
            },
            "to": fcm_token,
            "Nick": title,
            "body": message,
            "priority": "high",
            "content_available": True,
        }

        # Send the notification
        result = push_service.notify_single_device(
            registration_id=fcm_token,
            message_title=title,
            message_body=message,
            data_message=data_message,
            content_available=True,
            extra_kwargs={"mutable_content": True},
        )

        # Print the result (optional)
        print(result)
        return result
    except Exception as exc:
        print(str(exc))
        pass
