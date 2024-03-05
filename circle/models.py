import json
import uuid

from django.db import models
from mptt.fields import TreeForeignKey
from mptt.models import MPTTModel


class BaseTimeStampedModel(models.Model):
    """
    Abstract model that contains created_at, updated_at
    To be inherited by all other models
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Topic(BaseTimeStampedModel):
    """
    Topic model represents a topic or sub-topic in your application.

    :param str name: The name of the topic.
    :param str image: The URL of the image related to the topic. (nullable)
    :param str description: The description of the topic. (nullable)
    :param str parent: The parent topic of this topic. (nullable)
    :param str type: The type of the topic. Choices: '1' (Topic), '2' (Sub Topic), '3' (Sub Sub Topic). Default: '1'.
    """

    TOPIC_TYPE = [("1", "Topic"), ("2", "Sub Topic"), ("3", "Sub Sub Topic")]

    name = models.CharField(max_length=255, db_index=True)
    image = models.URLField(null=True, max_length=255, blank=True)
    description = models.TextField(blank=True, null=True)

    parent = models.ForeignKey(
        "self",
        related_name="parent_topic",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        db_index=True,
    )
    type = models.CharField(max_length=5, choices=TOPIC_TYPE, default=1, db_index=True)

    def __str__(self):
        return f"ID: {self.id} Name: {self.name}"


class Circle(BaseTimeStampedModel, MPTTModel):
    """
    Circle model represents a community or group of members united by a common interest or purpose.

    :param str name: The name of the circle.
    :param str image: The URL of the image associated with the circle.
    :param str description: A description of the circle.
    :param str link: A link associated with the circle.
    :param str privacy: The privacy setting of the circle. Choices are 'Public' or 'Private'.
    :param UUID room_id: A unique identifier for the circle's room.
    :param bool is_purchased: Whether the circle has been purchased or not.
    :param dict branding: A dictionary containing branding information for the circle.
    :param bool is_tenant: Whether the circle is a tenant or not.
    :param str sites: A string containing information about the circle's associated sites.
    :param str about_me: Additional information or notes about the circle.
    :param str circle_type: The type of the circle. Choices are 'PhoneVerified', 'Basic', or 'FullyVerified'.
    :param str sub_circle_status: The status of sub-circles within this circle. Choices are 'Approved', 'Rejected', or 'Pending'.
    :param bool hierarchy: Whether the circle has a hierarchy or not.
    :param int circle_users_count: The count of users associated with the circle.
    :param int total_children_count: The total count of children circles.
    :param int sub_circle_count: The count of sub-circles within this circle.
    :param int gensis_circle_id: The ID of the genesis circle for this circle.
    :param bool app_id: Whether the circle has an associated app ID or not.

    :param str owner_id: The ID of the circle's owner.

    :param Circle parent: The parent circle of this circle. (ForeignKey relationship)

    :param Topic topic: The topic associated with this circle. (ForeignKey relationship)

    Note: This model inherits from the BaseTimeStampedModel class.
    """

    PRIVACY_OPTIONS = [("1", "Public"), ("2", "Private")]
    CIRCLE_TYPES = [("1", "PhoneVerified"), ("2", "Basic"), ("3", "FullyVerified")]
    SUB_CIRCLE_STATUS = [("1", "Approved"), ("2", "Rejected"), ("3", "Pending")]

    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True)
    image = models.URLField(null=True, max_length=255, blank=True)
    link = models.CharField(max_length=255, blank=True, null=True)
    privacy = models.CharField(max_length=5, choices=PRIVACY_OPTIONS, default=2, db_index=True)
    room_id = models.UUIDField(default=uuid.uuid4, editable=False)
    is_purchased = models.BooleanField(default=False)
    branding = models.JSONField(blank=True, null=True)
    is_tenant = models.BooleanField(default=False)
    sites = models.CharField(max_length=200, blank=True, null=True)
    about_me = models.TextField(blank=True)
    circle_type = models.CharField(max_length=5, choices=CIRCLE_TYPES, default=3, db_index=True)
    sub_circle_status = models.CharField(max_length=5, choices=SUB_CIRCLE_STATUS, default=1)
    hierarchy = models.BooleanField(default=False)
    circle_users_count = models.IntegerField(default=0)
    total_children_count = models.IntegerField(default=0)
    sub_circle_count = models.IntegerField(default=0)
    gensis_circle_id = models.IntegerField(default=0)
    app_id = models.BooleanField(default=False)
    level_1 = models.IntegerField(null=True)
    level_2 = models.IntegerField(null=True)
    level_3 = models.IntegerField(null=True)
    level_4 = models.IntegerField(null=True)
    level_5 = models.IntegerField(null=True)
    level_6 = models.IntegerField(null=True)
    level_7 = models.IntegerField(null=True)

    owner_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)

    parent = TreeForeignKey(
        "self",
        related_name="parent_circle",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        db_index=True,
    )
    topic = models.ManyToManyField(Topic, blank=True)

    university = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    college = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    program = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    stream = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    department = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    specialization = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    designation = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    category = models.CharField(
        max_length=255, default="education", null=True, blank=True, db_index=True
    )

    class MPTTMeta:
        order_insertion_by = ["name"]

    def __str__(self):
        return f"ID: {self.id}, Name: {self.name}"

    def set_sites(self, value):
        self.sites = json.dumps(value)

    def get_sites(self):
        return json.loads(self.sites)

    def get_parent_circles(self):
        return self.get_ancestors(include_self=True)


class CircleRole(BaseTimeStampedModel):
    """
    Represents a circle's role model for managing roles and permissions in the circles .

    :param str name: The name of the user.
    :param int role: The role of the user. Possible values are:

        - DEFAULT_ADMIN (0): A default administrative user.
        - CHIEF_ADMIN (10): The chief administrative user with the highest privileges.
        - ADMIN (20): An administrative user with standard privileges.
        - MODERATOR (30): A user with moderator privileges.
        - MEMBER (40): A regular member with basic privileges.

    :param str permissions: Optional. A string representing the user's additional permissions.

    Note: The `role` field should be set to one of the predefined constants above. It determines the level of access
    and permissions the user has within the circles.
    """

    DEFAULT_ADMIN = 0
    CHIEF_ADMIN = 10
    ADMIN = 20
    MODERATOR = 30
    MEMBER = 40

    name = models.CharField(max_length=255, db_index=True)
    role = models.IntegerField(default=10, db_index=True)
    permissions = models.CharField(max_length=200, blank=True, null=True)

    def set_permissions(self, value):
        self.permissions = json.dumps(value)

    def get_permissions(self):
        return json.loads(self.permissions)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError

        if self.role not in [0, 10, 20, 30, 40]:
            raise ValidationError("Invalid Role")
        else:
            super(CircleRole, self).save(*args, **kwargs)


class CircleSubscriberRole(BaseTimeStampedModel):
    """
    Represents the relationship between a Circle and its Subscribers, specifying their roles.

    Attributes:
        circle (Circle): The Circle to which the subscriber belongs.
        role (CircleRole): The role of the subscriber within the Circle.
        user_id (str, optional): An identifier for the subscriber user (can be null/blank).
    """

    """
    CircleSubscriberRole model represents a subscriber's role in a specific Circle within the application.

        :param Circle circle: The Circle to which the subscriber is associated.
        :param CircleRole role: The role of the subscriber within the Circle.
        :param str user_id: The unique identifier of the user who is the subscriber.
    """
    circle = models.ForeignKey(
        Circle,
        related_name="subscribers",
        on_delete=models.CASCADE,
        db_index=True,
    )
    role = models.ForeignKey(
        CircleRole,
        related_name="subscribers",
        on_delete=models.CASCADE,
    )
    user_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        db_index=True,
    )

    def __str__(self):
        return f"User: {self.user_id}, Circle: {self.circle}, Role: {self.role}"
