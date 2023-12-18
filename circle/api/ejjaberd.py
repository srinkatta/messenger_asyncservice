import json
from urllib.error import HTTPError

import requests
from loguru import logger

from event_process_service import settings


def make_request(url, method, data={}, params={}):
    """
    Make an HTTP request to the specified URL with the given method, data, and parameters.

    Args:
        url (str): The URL to which the request will be sent.
        method (str): The HTTP method for the request (e.g., "GET", "POST", "PUT", "DELETE").
        data (dict, optional): The JSON data to be sent in the request body. Defaults to an empty dictionary.
        params (dict, optional): The query parameters to be included in the request. Defaults to an empty dictionary.

    Returns:
        requests.Response: The HTTP response object if the request is successful.

    Raises:
        HTTPError: If an HTTP error status code (4xx or 5xx) is returned by the server.
        Exception: If any other error occurs during the request.
    """
    try:
        headers = {
            "content-type": "application/json",
            "Authorization": settings.XMPP_AUTHORIZATION,
        }
        response = requests.request(
            method, url, data=json.dumps(data), params=params, headers=headers
        )
        response.raise_for_status()
        return response
    except (HTTPError, Exception) as e:
        logger.exception(e)
        raise


def member_xmpp_room_subscribe(user_jid, room_id):
    """
    Subscribe a user/member to an XMPP room.

    Args:
        user_jid (str): The JID (Jabber ID) of the user/member which is being added to the circle.
        room_id (str): The ID of the XMPP room (circle) to which the user/member is being subscribed.

    Raises:
        Exception: If an error occurs during the subscription process.
    """
    url = "{}{}".format(settings.XMPP_SERVER_URL, "api/subscribe_room")
    jid = user_jid.split("@")[0]
    data = {
        "user": user_jid,
        "nick": jid,
        "room": "{}@{}.{}".format(room_id, "conference", settings.XMPP_HOST),
        "nodes": "urn:xmpp:mucsub:nodes:messages",
    }
    try:
        make_request(url, "POST", data=data)
        logger.info("User successfully subscribed in room at XMPP server")
    except Exception as e:
        logger.exception("Error subscribing user at in room at XMPP server %s" % e)


def member_xmpp_room_unsubscribe(user_jid, room_id):
    """
    Unsubscribe a user/member from an XMPP room.

    Args:
        user_jid (str): The JID (Jabber ID) of the user/member which is being removed from the circle.
        room_id (str): The ID of the XMPP room (circle) from which the user/member is being unsubscribed.

    Raises:
        Exception: If an error occurs during the unsubscription process.
    """

    url = "{}{}".format(settings.XMPP_SERVER_URL, "api/unsubscribe_room")
    data = {
        "user": user_jid,
        "room": "{}@{}.{}".format(room_id, "conference", settings.XMPP_HOST),
    }
    try:
        make_request(url, "POST", data=data)
        logger.info("User successfully unsubscribed in room at XMPP server")
    except Exception as e:
        logger.exception("Error unsubscribing user at in room at XMPP server %s" % e)
