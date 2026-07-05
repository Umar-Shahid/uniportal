"""
REST API tests: JWT token issuance, course listing, role-scoped
enrollment listing, and transcript permission boundaries.

Run with: python manage.py test api
"""

from rest_framework.test import APITestCase
from rest_framework import status

from accounts.models import Department, User
from courses.models import Course, Enrollment, Semester


class JWTAuthTests(APITestCase):
    def setUp(self):
        self.student = User.objects.create_user(username="ali", password="Pass@1234", role="student")

    def test_obtain_and_use_token(self):
        response = self.client.post("/api/token/", {"username": "ali", "password": "Pass@1234"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        access = response.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_wrong_password_rejected(self):
        response = self.client.post("/api/token/", {"username": "ali", "password": "wrong"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthenticated_request_rejected(self):
        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class APIDataScopingTests(APITestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.sem = Semester.objects.create(
            name="Fall 2026", start_date="2026-09-01", end_date="2026-12-20", is_active=True
        )
        self.faculty = User.objects.create_user(
            username="prof_khan", password="Pass@1234", role="faculty", department=self.dept
        )
        self.course = Course.objects.create(
            code="CS401", name="Distributed Systems", department=self.dept,
            semester=self.sem, faculty=self.faculty, max_seats=5, credit_hours=3,
        )
        self.ali = User.objects.create_user(username="ali", password="Pass@1234", role="student")
        self.sara = User.objects.create_user(username="sara", password="Pass@1234", role="student")
        self.enrollment_ali = Enrollment.objects.create(student=self.ali, course=self.course, grade="A")
        self.enrollment_sara = Enrollment.objects.create(student=self.sara, course=self.course, grade="B")

    def _auth_as(self, username, password="Pass@1234"):
        response = self.client.post("/api/token/", {"username": username, "password": password})
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")

    def test_course_list_shows_seats_available(self):
        self._auth_as("ali")
        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, 200)
        course_data = response.data["results"][0]
        self.assertEqual(course_data["code"], "CS401")
        self.assertEqual(course_data["seats_available"], 3)  # 5 max - 2 enrolled

    def test_student_sees_only_own_enrollments(self):
        self._auth_as("ali")
        response = self.client.get("/api/enrollments/")
        usernames = [e["student_username"] for e in response.data["results"]]
        self.assertEqual(usernames, ["ali"])

    def test_student_can_view_own_transcript(self):
        self._auth_as("ali")
        response = self.client.get(f"/api/students/{self.ali.id}/transcript/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["gpa"], 4.0)
        self.assertEqual(len(response.data["courses"]), 1)

    def test_student_cannot_view_others_transcript(self):
        self._auth_as("ali")
        response = self.client.get(f"/api/students/{self.sara.id}/transcript/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_view_any_transcript(self):
        User.objects.create_user(username="the_admin", password="Pass@1234", role="admin")
        self._auth_as("the_admin")
        response = self.client.get(f"/api/students/{self.sara.id}/transcript/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["gpa"], 3.0)
