from django.contrib import admin
from mptt.admin import MPTTModelAdmin

from circle.models import Circle, CircleRole, CircleSubscriberRole, Topic

admin.site.register(Circle, MPTTModelAdmin)
admin.site.register(CircleRole)
admin.site.register(CircleSubscriberRole)
admin.site.register(Topic)
