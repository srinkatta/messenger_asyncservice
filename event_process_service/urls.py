"""
URL configuration for event_process_service project.
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from common.choices import EnvironmentChoices
from event_process_service.router_urls import router_urlpatterns


def trigger_error(request):
    raise ValueError("[SENTRY] -- This is a deliberate error for testing purposes")


urlpatterns = [
    path("api/events/", include(router_urlpatterns)),
    path("api/events/admin/", admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),
    path("api/contacts/sentry-debug/", trigger_error),
]

# Restrict access to schema according to Environment
if settings.ENVIRONMENT not in [
    EnvironmentChoices.PRODUCTION.value,
    EnvironmentChoices.QA.value,
]:
    urlpatterns += [
        path("api/events/schema/", SpectacularAPIView.as_view(), name="schema"),
        path(
            "api/events/schema/swagger-ui/",
            SpectacularSwaggerView.as_view(url_name="schema"),
            name="swagger-ui",
        ),
        path(
            "api/events/schema/redoc/",
            SpectacularRedocView.as_view(url_name="schema"),
            name="redoc",
        ),
    ]
