from pyfcm import FCMNotification

from event_process_service import settings


def send_push_notification(
    fcm_token: str,
):
    try:
        push_service = FCMNotification(api_key=settings.FCM_API_KEY)

        # Customize your notification payload
        notification_payload = {
            "title": "Success: Message Posting Complete",
            "body": "Success: Message Posting Complete",
        }

        # Send the notification
        result = push_service.notify_single_device(
            registration_id=fcm_token,
            data_message=notification_payload,
        )

        # Print the result (optional)
        print(result)
        return result
    except Exception as exc:
        print(str(exc))
        pass
