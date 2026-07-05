from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

app_name = "api"

urlpatterns = [
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    path("courses/", views.CourseListAPIView.as_view(), name="course_list"),
    path("enrollments/", views.EnrollmentListAPIView.as_view(), name="enrollment_list"),
    path("students/<int:student_id>/transcript/", views.StudentTranscriptAPIView.as_view(), name="student_transcript"),
]
