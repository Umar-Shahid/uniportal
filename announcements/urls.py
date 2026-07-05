from django.urls import path

from . import views

app_name = "announcements"

urlpatterns = [
    path("course/<int:course_id>/post/", views.post_announcement, name="post"),
]
