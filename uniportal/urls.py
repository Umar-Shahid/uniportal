"""
Root URL configuration for the UniPortal project.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),

    path("accounts/", include("accounts.urls")),
    path("courses/", include("courses.urls")),
    path("announcements/", include("announcements.urls")),
    path("audit/", include("audit.urls")),

    # / -> dashboard router -> login if not authenticated, else role dashboard
    path("", RedirectView.as_view(pattern_name="accounts:dashboard_router", permanent=False)),

    # REST API (JWT-authenticated)
    path("api/", include("api.urls")),
]
