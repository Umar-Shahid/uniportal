from django.urls import path

from . import views

app_name = "audit"

urlpatterns = [
    path("logs/", views.audit_log_viewer, name="log_viewer"),
]
