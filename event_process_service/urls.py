"""
URL configuration for event_process_service project.
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from event_process_service.router_urls import router_urlpatterns

urlpatterns = [
    path("api/events/", include(router_urlpatterns)),
    path("api/events/admin/", admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),
    #path("api/events/silk/", include("silk.urls", namespace="silk")),
    path("api/events/schema/", SpectacularAPIView.as_view(), name="schema"),
    # Optional UI:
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
