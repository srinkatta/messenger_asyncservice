from loguru import logger

from circle.models import Circle, CircleSubscriberRole


def get_circle_by_id(circle_id: int) -> Circle:
    """
    Retrieve a Circle object by its ID.

    Parameters:
        circle_id (int): The ID of the Circle to retrieve.

    Returns:
        Circle: The Circle object matching the given ID.

    Raises:
        Circle.DoesNotExist: If no Circle exists with the given ID.

    Note:
        - This function fetches the Circle object from the database based on its primary key (ID).
        - If the Circle with the specified ID does not exist, it raises a Circle.DoesNotExist exception.
    """
    try:
        return Circle.objects.get(pk=circle_id)
    except Circle.DoesNotExist:
        logger.error("no circle exist with the given id")


def get_level(circle: Circle):
    """
    Calculate the level of a Circle in the hierarchy.

    Parameters:
        circle (Circle): The Circle object for which the level needs to be determined.

    Returns:
        int: The level of the Circle in the hierarchy.

    Note:
        - The level of a Circle is determined by counting the number of parent Circles in the hierarchy.
        - If the Circle has no parent (i.e., it is the root of the hierarchy), the level is 0.
        - If the Circle has one parent, its level is 1, and so on.
    """
    return circle.get_level()


def get_maximum_level(circle, count):
    # TODO: revisit this
    """
    Calculate the maximum level of the hierarchy from a given Circle.

    Parameters:
        circle (Circle): The starting Circle from which to calculate the maximum level.
        count (int): The current count of levels in the hierarchy.

    Returns:
        int: The maximum level of the hierarchy starting from the given Circle.

    Note:
        - This function recursively traverses the hierarchy of Circles to find the maximum level.
        - The count parameter should be passed as 0 when initially calling the function.
    """
    childs = Circle.objects.filter(parent=circle.id)
    if childs:
        count = count + 1
        for c in childs:
            count = get_maximum_level(c, count)
    return count


def get_all_children(circle: Circle, include_self: bool = False):
    """
    Get all the children Circles of the given Circle in the hierarchy.

    Parameters:
        circle (Circle): The Circle object for which to retrieve all children.
        include_self (bool): Whether to include the given Circle in the result or not.
                             Default is False.

    Returns:
        QuerySet: A QuerySet containing all the children Circles of the given Circle.

    """
    return circle.get_descendants(include_self=include_self)


def get_total_children_count(circle):
    """
    Get the total number of children Circles, including the given Circle, in the hierarchy.

    Parameters:
        circle (Circle): The Circle object for which to calculate the total children count.

    Returns:
        int: The total number of children Circles in the hierarchy, including the given Circle.

    Note:
        - This function uses the 'get_all_children' function to fetch all children Circles
          in the hierarchy, and then calculates the count.
        - The given Circle itself is also counted as a child, so the final count is reduced by 1.
    """
    total_count = get_all_children(circle, include_self=True)
    return len(total_count) - 1


def get_circle_users_count(circle):
    """
    Get the total count of distinct users associated with the given Circle.

    Parameters:
        circle (Circle): The Circle object for which to calculate the total user count.

    Returns:
        int: The total count of distinct users associated with the Circle.

    Note:
        - This function queries the 'CircleSubscriberRole' model to retrieve all user IDs
          associated with the given Circle and then counts the distinct user IDs.
        - The 'Default Admin' role users are excluded from the count.
    """
    circle_role = (
        CircleSubscriberRole.objects.filter(circle=circle)
        .values_list("user_id", flat=True)
        .distinct()
    )
    circle_users = circle_role.exclude(role__name="Default Admin")
    return circle_users.count()


def get_sub_circle_count(obj):
    """
    Get the count of sub-circles (children) under the given Circle.

    Parameters:
        obj (Circle): The Circle object for which to calculate the sub-circle count.

    Returns:
        int: The count of sub-circles (children) under the given Circle.
    """
    circles = Circle.objects.filter(parent=obj.id)
    return circles.count()


def get_gensis_circle_id(circle: Circle):
    """
    Get the ID of the genesis circle for the given Circle instance.

    Parameters:
        circle (Circle): The Circle instance for which to get the genesis circle ID.

    Returns:
        int: The ID of the genesis circle for the given Circle instance.

    Note:
        - If the given Circle is the root (has no parent), its own ID is returned.
        - If the given Circle has parents, the ID of the root parent (genesis circle) is returned.
    """
    return circle.get_root().id


def get_hierarchy_status(circle: Circle, user_id):
    """
    Get the hierarchy status of the given Circle for the specified user.

    Parameters:
        circle (Circle): The Circle object for which to check the hierarchy status.
        user_id (int): The ID of the user whose hierarchy status is to be checked.

    Returns:
        bool: True if the user has hierarchy status in the Circle, False otherwise.

    Note:
        - The hierarchy status is checked based on whether the user is the root parent or
          a member of the root parent Circle hierarchy.
    """
    if not circle.parent:
        return get_hierarchy_status_for_root(circle, user_id)

    parents = circle.get_parent_circles()
    if parents:
        root_parent = parents.order_by().first()
        return get_hierarchy_status_for_non_root(circle, root_parent, user_id)

    return False


def get_hierarchy_status_for_root(circle: Circle, user_id):
    """
    Get the hierarchy status for the specified user in the given Circle, considering the Circle as the root.

    Parameters:
        circle (Circle): The Circle object for which to check the hierarchy status.
        user_id (int): The ID of the user whose hierarchy status is to be checked.

    Returns:
        bool: True if the user has hierarchy status in the Circle, False otherwise.

    Note:
        - The function checks whether the user is the chief admin of the given Circle or any of its sub-circles.
        - If the Circle has sub-circles, it checks if the user is the chief admin of all sub-circles.
        - If the Circle has multiple owners, it checks if the user is the chief admin of any sub-circle with the same owner.
        - If the Circle is the root and has no sub-circles, it returns False.
    """
    admin = CircleSubscriberRole.objects.filter(circle=circle, user_id=user_id)
    chief_admin = admin[0].role.role if admin else ""
    childrens = get_all_children(circle, include_self=True)

    if len(childrens) > 1:
        user_role = []
        for children in childrens:
            child = CircleSubscriberRole.objects.filter(circle=children, user_id=user_id)
            tuser_role = child[0].role.role if child else ""
            result = True if tuser_role == 10 and chief_admin == 10 else False
            user_role.append(result)

        if False in user_role:
            hierarchy = [
                True if chief_admin == 10 and children.owner_id == user_id else False
                for children in childrens
            ]
            for children in childrens:
                if children.owner_id == circle.owner_id:
                    if False in hierarchy:
                        return False
                    return True
                if children.owner_id != circle.owner_id:
                    if False in hierarchy:
                        return False
                    return True
                return False
            return False

        return True

    return False


def get_hierarchy_status_for_non_root(circle, root_parent, user_id):
    """
    Get the hierarchy status for the specified user in the given Circle, considering the Circle as a non-root circle.

    Parameters:
        circle (Circle): The Circle object for which to check the hierarchy status.
        root_parent (Circle): The root parent Circle object of the given Circle.
        user_id (int): The ID of the user whose hierarchy status is to be checked.

    Returns:
        bool: True if the user has hierarchy status in the Circle, False otherwise.

    Note:
        - The function checks whether the user is the owner of the Circle or any of its sibling Circles with the same owner.
        - If the Circle has multiple owners, it checks if the user is the owner of any sibling Circle with the same owner.
    """
    childrens = get_all_children(root_parent, include_self=True)
    if len(childrens) >= 1:
        hierarchy = [
            True if children.owner_id == root_parent.owner_id else False for children in childrens
        ]
        if False in hierarchy:
            return False
        return True

    return False


def update_parent_hierarchy(parent, hierarchy: bool = False):
    """
    Update the hierarchy status and other related attributes for the parent Circle.

    Parameters:
        parent (Circle): The parent Circle object to update.
        hierarchy (bool, optional): The hierarchy status to set for the parent Circle. If not provided, the hierarchy
                                    status is determined based on the Circle's owner's hierarchy status.

    Note:
        - The function updates the hierarchy status and other attributes like sub_circle_count and total_children_count
          for the parent Circle.
        - If the 'hierarchy' parameter is not provided, the function calculates the hierarchy status based on the
          parent Circle's owner's hierarchy status.
    """
    if parent:
        parent.hierarchy = hierarchy if hierarchy else get_hierarchy_status(parent, parent.owner_id)
        parent.sub_circle_count = get_sub_circle_count(parent)
        parent.total_children_count = get_total_children_count(parent)
        parent.save()


def circle_properties_update(instance, hierarchy: bool = False):
    """
    Update the properties of the Circle instance.

    Parameters:
        instance (Circle): The Circle instance to update.
        hierarchy (bool, optional): The hierarchy status to set for the Circle. If not provided, the hierarchy status is
                                    determined based on the Circle's owner's hierarchy status.

    Note:
        - The function updates various properties of the Circle instance, including 'gensis_circle_id', 'hierarchy',
          'subcircle_count', 'total_children_count', and 'circle_users_count'.
        - If the 'hierarchy' parameter is not provided, the function calculates the hierarchy status based on the
          Circle's owner's hierarchy status.
        - Additionally, the function updates the parent Circle's hierarchy status using 'update_parent_hierarchy'.
    """
    instance.gensis_circle_id = get_gensis_circle_id(instance)
    instance.hierarchy = get_hierarchy_status(instance, instance.owner_id)
    instance.subcircle_count = get_sub_circle_count(instance)
    instance.total_children_count = get_total_children_count(instance)
    instance.circle_users_count = get_circle_users_count(instance)
    instance.save()
    update_parent_hierarchy(instance.parent, hierarchy=hierarchy)

import json
from event_process_service import settings
import requests
from requests.exceptions import HTTPError
import logging
def make_request(url, method, data={}, params={}):
    """
    Make an HTTP request to a specified URL.

    Args:
        url (str): The target URL for the HTTP request.
        method (str): The HTTP method to use (e.g., 'GET', 'POST', etc.).
        data (dict, optional): The request payload data in JSON format. Default is an empty dictionary.
        params (dict, optional): Query parameters to include in the request. Default is an empty dictionary.

    Returns:
        requests.Response: The HTTP response object.

    Raises:
        HTTPError: If the HTTP request returns a non-200 status code.
        Exception: For other unexpected errors during the request.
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
        print(response)
        return response

    except (HTTPError, Exception) as e:
        logging.error(e)
        raise e