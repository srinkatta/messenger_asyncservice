from circle import models as circle_models
from circle.api import ejjaberd as ejjaberd_utils
from circle.api import utils as circle_utils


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
        parent.hierarchy = (
            hierarchy if hierarchy else circle_utils.get_hierarchy_status(parent, parent.owner_id)
        )
        parent.sub_circle_count = circle_utils.get_sub_circle_count(parent)
        parent.total_children_count = circle_utils.get_total_children_count(parent)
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
    instance.gensis_circle_id = circle_utils.get_gensis_circle_id(instance)
    instance.hierarchy = circle_utils.get_hierarchy_status(instance, instance.owner_id)
    instance.subcircle_count = circle_utils.get_sub_circle_count(instance)
    instance.total_children_count = circle_utils.get_total_children_count(instance)
    instance.circle_users_count = circle_utils.get_circle_users_count(instance)
    instance.save()
    update_parent_hierarchy(instance.parent, hierarchy=hierarchy)


def transfer_hierarchy(circle, user):
    """
    Transfer circle hierarchy to a new user.

    This function transfers the circle hierarchy from the current chief admin to a new user.

    Args:
        circle (Circle): The circle whose hierarchy is being transferred.
        user (dict): The information of the new user who will become the chief admin.

    Returns:
        bool: True if the hierarchy transfer is successful, False otherwise.
    """
    role = circle_models.CircleRole.objects.get(role=circle_models.CircleRole.CHIEF_ADMIN)
    member = circle_models.CircleRole.objects.get(role=circle_models.CircleRole.MEMBER)

    chief_admin = circle_models.CircleSubscriberRole.objects.filter(circle=circle, role=role)
    chief_admin.update(role=member)

    circle_role = circle_models.CircleSubscriberRole.objects.filter(
        user_id=user["id"], circle=circle
    )
    if not circle_role:
        circle_models.CircleSubscriberRole.objects.create(
            user_id=user["id"], role=role, circle=circle
        )
        ejjaberd_utils.member_xmpp_room_subscribe(user_jid=user["jid"], room_id=circle.room_id)
    else:
        circle_role[0].role = role
        circle_role[0].save()

    # Update circle properties
    circle_properties_update(circle, hierarchy=True)
    return True
