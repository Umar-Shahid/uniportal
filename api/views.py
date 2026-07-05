from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from courses.models import Course, Enrollment

from .serializers import CourseSerializer, EnrollmentSerializer, TranscriptEntrySerializer


class CourseListAPIView(generics.ListAPIView):
    """GET /api/courses/ — list all courses. Any authenticated user."""

    queryset = Course.objects.select_related("department", "semester", "faculty").all()
    serializer_class = CourseSerializer
    permission_classes = [permissions.IsAuthenticated]


class EnrollmentListAPIView(generics.ListAPIView):
    """GET /api/enrollments/ — students see only their own enrollments;
    faculty see enrollments in courses they teach; admin/staff see all."""

    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Enrollment.objects.select_related("student", "course")
        if user.role == "student":
            return qs.filter(student=user)
        if user.role == "faculty":
            return qs.filter(course__faculty=user)
        # admin / staff
        return qs


class StudentTranscriptAPIView(APIView):
    """GET /api/students/<id>/transcript/ — the student themself, or an
    admin/staff member, can view a transcript. Faculty/other students can't."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, student_id):
        requester = request.user
        if requester.role not in ("admin", "staff") and requester.id != int(student_id):
            raise PermissionDenied("You may only view your own transcript.")

        student = User.objects.filter(pk=student_id, role="student").first()
        if student is None:
            return Response({"detail": "Student not found."}, status=404)

        enrollments = (
            Enrollment.objects.filter(student=student)
            .select_related("course", "course__semester")
            .order_by("-course__semester__start_date")
        )
        data = TranscriptEntrySerializer(enrollments, many=True).data

        total_points, total_credits = 0.0, 0
        for e in enrollments:
            if e.grade_points is not None:
                total_points += e.grade_points * e.course.credit_hours
                total_credits += e.course.credit_hours
        gpa = round(total_points / total_credits, 2) if total_credits else None

        return Response({
            "student": student.username,
            "gpa": gpa,
            "courses": data,
        })
