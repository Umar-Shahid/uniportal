"""
Automated tests for the courses app: seat-limit enforcement, duplicate
enrollment blocking, and GPA point mapping.

Run with:  python manage.py test courses
"""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from accounts.models import Department, User
from .models import Course, Enrollment, Semester


class EnrollmentConstraintTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.sem = Semester.objects.create(
            name="Fall 2026",
            start_date="2026-09-01",
            end_date="2026-12-20",
            is_active=True,
        )
        self.faculty = User.objects.create_user(
            username="prof_khan", password="Pass@1234", role="faculty", department=self.dept
        )
        self.course = Course.objects.create(
            code="CS401",
            name="Distributed Systems",
            department=self.dept,
            semester=self.sem,
            faculty=self.faculty,
            max_seats=2,
            credit_hours=3,
        )
        self.s1 = User.objects.create_user(username="ali", password="Pass@1234", role="student")
        self.s2 = User.objects.create_user(username="sara", password="Pass@1234", role="student")
        self.s3 = User.objects.create_user(username="bilal", password="Pass@1234", role="student")

    def test_seat_limit_enforced(self):
        Enrollment.objects.create(student=self.s1, course=self.course)
        Enrollment.objects.create(student=self.s2, course=self.course)
        self.assertTrue(self.course.is_full)

        overflow = Enrollment(student=self.s3, course=self.course)
        with self.assertRaises(ValidationError):
            overflow.full_clean()

    def test_duplicate_enrollment_blocked(self):
        Enrollment.objects.create(student=self.s1, course=self.course)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(student=self.s1, course=self.course)

    def test_grade_points_mapping(self):
        enrollment = Enrollment.objects.create(student=self.s1, course=self.course, grade="A")
        self.assertEqual(enrollment.grade_points, 4.0)

    def test_seats_available_decrements(self):
        self.assertEqual(self.course.seats_available, 2)
        Enrollment.objects.create(student=self.s1, course=self.course)
        self.assertEqual(self.course.seats_available, 1)


class StudentDashboardViewTests(TestCase):
    """Exercises the actual HTTP flow: login -> view catalog -> one-click
    enroll -> dashboard/transcript reflect it -> GPA calculates correctly."""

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
            semester=self.sem, faculty=self.faculty, max_seats=1, credit_hours=3,
        )
        self.student = User.objects.create_user(
            username="ali", password="Pass@1234", role="student", department=self.dept
        )
        self.client.login(username="ali", password="Pass@1234")

    def test_login_redirects_student_to_student_dashboard(self):
        response = self.client.get(reverse("accounts:dashboard_router"), follow=True)
        self.assertRedirects(response, reverse("courses:student_dashboard"))

    def test_catalog_shows_open_seat(self):
        response = self.client.get(reverse("courses:catalog"))
        self.assertContains(response, "CS401")
        self.assertContains(response, "1/1 open")

    def test_one_click_enroll_then_full(self):
        response = self.client.post(reverse("courses:enroll", args=[self.course.id]), follow=True)
        self.assertEqual(Enrollment.objects.filter(student=self.student, course=self.course).count(), 1)
        self.assertContains(response, "Enrolled in CS401")

        # A second student trying the now-full course should be rejected.
        other = User.objects.create_user(username="sara", password="Pass@1234", role="student")
        self.client.login(username="sara", password="Pass@1234")
        response = self.client.post(reverse("courses:enroll", args=[self.course.id]), follow=True)
        self.assertEqual(Enrollment.objects.filter(course=self.course).count(), 1)
        self.assertContains(response, "no seats available")

    def test_transcript_gpa_after_grade(self):
        enrollment = Enrollment.objects.create(student=self.student, course=self.course, grade="A")
        response = self.client.get(reverse("courses:transcript"))
        self.assertContains(response, "CS401")
        self.assertContains(response, "4.0")

    def test_faculty_cannot_access_student_dashboard(self):
        self.client.login(username="prof_khan", password="Pass@1234")
        response = self.client.get(reverse("courses:student_dashboard"))
        self.assertNotEqual(response.status_code, 200)


class FacultyModuleTests(TestCase):
    """Faculty dashboard, grade entry, course materials, and announcements —
    including that a faculty member can't touch a course they don't teach."""

    def setUp(self):
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.sem = Semester.objects.create(
            name="Fall 2026", start_date="2026-09-01", end_date="2026-12-20", is_active=True
        )
        self.prof_khan = User.objects.create_user(
            username="prof_khan", password="Pass@1234", role="faculty", department=self.dept
        )
        self.prof_ahmed = User.objects.create_user(
            username="prof_ahmed", password="Pass@1234", role="faculty", department=self.dept
        )
        self.course = Course.objects.create(
            code="CS401", name="Distributed Systems", department=self.dept,
            semester=self.sem, faculty=self.prof_khan, max_seats=5, credit_hours=3,
        )
        self.student = User.objects.create_user(
            username="ali", password="Pass@1234", role="student", department=self.dept
        )
        self.enrollment = Enrollment.objects.create(student=self.student, course=self.course)
        self.client.login(username="prof_khan", password="Pass@1234")

    def test_faculty_dashboard_shows_course_and_pending_grade_count(self):
        response = self.client.get(reverse("courses:faculty_dashboard"))
        self.assertContains(response, "CS401")
        self.assertContains(response, "1")  # 1 pending grade

    def test_grade_entry_updates_enrollment(self):
        response = self.client.post(
            reverse("courses:roster", args=[self.course.id]),
            {f"grade_{self.enrollment.id}": "A"},
            follow=True,
        )
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.grade, "A")
        self.assertContains(response, "Grades updated")

    def test_invalid_grade_value_rejected(self):
        response = self.client.post(
            reverse("courses:roster", args=[self.course.id]),
            {f"grade_{self.enrollment.id}": "Z"},
            follow=True,
        )
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.grade, "")  # unchanged
        self.assertContains(response, "not a valid grade")

    def test_faculty_cannot_manage_another_faculty_course(self):
        self.client.login(username="prof_ahmed", password="Pass@1234")
        response = self.client.get(reverse("courses:roster", args=[self.course.id]), follow=True)
        self.assertContains(response, "not assigned to that course")
        response = self.client.post(
            reverse("courses:roster", args=[self.course.id]),
            {f"grade_{self.enrollment.id}": "A"},
            follow=True,
        )
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.grade, "")  # untouched by the wrong professor

    def test_upload_material_url_or_text(self):
        response = self.client.post(
            reverse("courses:upload_material", args=[self.course.id]),
            {"title": "Lecture 1 slides", "url": "https://example.com/slides.pdf", "content": ""},
            follow=True,
        )
        self.assertContains(response, "Lecture 1 slides")

        # Neither URL nor content provided -> rejected
        response = self.client.post(
            reverse("courses:upload_material", args=[self.course.id]),
            {"title": "Empty material", "url": "", "content": ""},
            follow=True,
        )
        self.assertContains(response, "Provide either a URL or text content")

    def test_post_announcement_visible_to_student(self):
        self.client.post(
            reverse("announcements:post", args=[self.course.id]),
            {"title": "Midterm moved", "body": "Midterm is now on the 15th."},
            follow=True,
        )
        self.client.login(username="ali", password="Pass@1234")
        response = self.client.get(reverse("courses:course_detail", args=[self.course.id]))
        self.assertContains(response, "Midterm moved")
        self.assertContains(response, "Midterm is now on the 15th.")

    def test_student_cannot_view_course_they_are_not_enrolled_in(self):
        other_course = Course.objects.create(
            code="CS999", name="Quantum Nonsense", department=self.dept,
            semester=self.sem, faculty=self.prof_khan, max_seats=5, credit_hours=3,
        )
        self.client.login(username="ali", password="Pass@1234")
        response = self.client.get(reverse("courses:course_detail", args=[other_course.id]), follow=True)
        self.assertContains(response, "not enrolled in that course")


class StaffModuleTests(TestCase):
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
            semester=self.sem, faculty=self.faculty, max_seats=1, credit_hours=3,
        )
        self.student = User.objects.create_user(
            username="ali", password="Pass@1234", role="student", department=self.dept
        )
        self.staff = User.objects.create_user(username="office_jane", password="Pass@1234", role="staff")
        self.client.login(username="office_jane", password="Pass@1234")

    def test_staff_dashboard_shows_student_count(self):
        response = self.client.get(reverse("courses:staff_dashboard"))
        self.assertContains(response, "1")  # 1 total student

    def test_staff_can_enroll_student(self):
        response = self.client.post(
            reverse("courses:staff_manage_enrollment", args=[self.student.id]),
            {"action": "enroll", "course_id": self.course.id},
            follow=True,
        )
        self.assertTrue(Enrollment.objects.filter(student=self.student, course=self.course).exists())
        self.assertContains(response, "Enrolled ali")

    def test_staff_can_withdraw_student(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        response = self.client.post(
            reverse("courses:staff_manage_enrollment", args=[self.student.id]),
            {"action": "withdraw", "course_id": self.course.id},
            follow=True,
        )
        self.assertFalse(Enrollment.objects.filter(student=self.student, course=self.course).exists())
        self.assertContains(response, "Withdrew ali")

    def test_staff_cannot_enroll_into_full_course(self):
        other_student = User.objects.create_user(username="sara", password="Pass@1234", role="student")
        Enrollment.objects.create(student=other_student, course=self.course)  # fills the 1 seat
        response = self.client.post(
            reverse("courses:staff_manage_enrollment", args=[self.student.id]),
            {"action": "enroll", "course_id": self.course.id},
            follow=True,
        )
        self.assertFalse(Enrollment.objects.filter(student=self.student, course=self.course).exists())
        self.assertContains(response, "is full")

    def test_staff_page_never_exposes_a_grade_field(self):
        Enrollment.objects.create(student=self.student, course=self.course, grade="A")
        response = self.client.get(reverse("courses:staff_manage_enrollment", args=[self.student.id]))
        self.assertNotContains(response, "name=\"grade")

    def test_student_cannot_access_staff_pages(self):
        self.client.login(username="ali", password="Pass@1234")
        response = self.client.get(reverse("courses:staff_dashboard"))
        self.assertNotEqual(response.status_code, 200)
