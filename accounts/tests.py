"""
Admin module tests: user CRUD, department management, and that the
audit log actually captures login, grade-change, enrollment, and
user-management actions.

Run with: python manage.py test accounts
"""

from django.test import TestCase
from django.urls import reverse

from audit.models import AuditLog
from courses.models import Course, Enrollment, Semester
from .models import Department, User


class AdminUserCRUDTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.admin = User.objects.create_user(
            username="the_admin", password="Pass@1234", role="admin"
        )
        self.client.login(username="the_admin", password="Pass@1234")

    def test_non_admin_cannot_access_user_list(self):
        User.objects.create_user(username="stu", password="Pass@1234", role="student")
        self.client.login(username="stu", password="Pass@1234")
        response = self.client.get(reverse("accounts:user_list"))
        self.assertNotEqual(response.status_code, 200)

    def test_admin_can_create_user(self):
        response = self.client.post(
            reverse("accounts:user_create"),
            {
                "username": "new_faculty",
                "email": "nf@uniportal.com",
                "first_name": "New",
                "last_name": "Faculty",
                "role": "faculty",
                "department": self.dept.id,
                "phone": "",
                "password1": "Sup3rSecure!9",
                "password2": "Sup3rSecure!9",
            },
            follow=True,
        )
        self.assertTrue(User.objects.filter(username="new_faculty", role="faculty").exists())
        self.assertContains(response, "created")

    def test_admin_can_edit_user_role(self):
        target = User.objects.create_user(username="flexible", password="Pass@1234", role="student")
        response = self.client.post(
            reverse("accounts:user_update", args=[target.id]),
            {
                "username": "flexible",
                "email": "",
                "first_name": "",
                "last_name": "",
                "role": "staff",
                "department": "",
                "phone": "",
                "is_active": "on",
            },
            follow=True,
        )
        target.refresh_from_db()
        self.assertEqual(target.role, "staff")

    def test_admin_cannot_delete_own_account(self):
        response = self.client.post(reverse("accounts:user_delete", args=[self.admin.id]), follow=True)
        self.assertTrue(User.objects.filter(id=self.admin.id).exists())
        self.assertContains(response, "can&#x27;t delete your own account")

    def test_admin_can_delete_other_user(self):
        target = User.objects.create_user(username="temp", password="Pass@1234", role="student")
        self.client.post(reverse("accounts:user_delete", args=[target.id]), follow=True)
        self.assertFalse(User.objects.filter(id=target.id).exists())

    def test_department_create_and_delete(self):
        self.client.post(reverse("accounts:department_list"), {"name": "Electrical Engineering", "code": "EE"})
        self.assertTrue(Department.objects.filter(code="EE").exists())

        ee = Department.objects.get(code="EE")
        self.client.post(reverse("accounts:department_delete", args=[ee.id]))
        self.assertFalse(Department.objects.filter(code="EE").exists())


class AuditLogTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name="Computer Science", code="CS")
        self.sem = Semester.objects.create(
            name="Fall 2026", start_date="2026-09-01", end_date="2026-12-20", is_active=True
        )
        self.admin = User.objects.create_user(username="the_admin", password="Pass@1234", role="admin")
        self.faculty = User.objects.create_user(
            username="prof_khan", password="Pass@1234", role="faculty", department=self.dept
        )
        self.student = User.objects.create_user(
            username="ali", password="Pass@1234", role="student", department=self.dept
        )
        self.course = Course.objects.create(
            code="CS401", name="Distributed Systems", department=self.dept,
            semester=self.sem, faculty=self.faculty, max_seats=5, credit_hours=3,
        )

    def test_login_is_logged(self):
        self.client.login(username="ali", password="Pass@1234")
        self.assertTrue(
            AuditLog.objects.filter(user=self.student, action=AuditLog.Action.LOGIN).exists()
        )

    def test_enrollment_is_logged(self):
        self.client.login(username="ali", password="Pass@1234")
        self.client.post(reverse("courses:enroll", args=[self.course.id]))
        self.assertTrue(
            AuditLog.objects.filter(user=self.student, action=AuditLog.Action.ENROLLMENT).exists()
        )

    def test_grade_change_is_logged(self):
        enrollment = Enrollment.objects.create(student=self.student, course=self.course)
        self.client.login(username="prof_khan", password="Pass@1234")
        self.client.post(
            reverse("courses:roster", args=[self.course.id]),
            {f"grade_{enrollment.id}": "B"},
        )
        log = AuditLog.objects.filter(user=self.faculty, action=AuditLog.Action.GRADE_CHANGE).first()
        self.assertIsNotNone(log)
        self.assertIn("ungraded to B", log.detail)

    def test_user_creation_is_logged(self):
        self.client.login(username="the_admin", password="Pass@1234")
        self.client.post(
            reverse("accounts:user_create"),
            {
                "username": "brand_new", "email": "", "first_name": "", "last_name": "",
                "role": "student", "department": "", "phone": "",
                "password1": "Sup3rSecure!9", "password2": "Sup3rSecure!9",
            },
        )
        self.assertTrue(
            AuditLog.objects.filter(user=self.admin, action=AuditLog.Action.USER_CREATED).exists()
        )

    def test_admin_dashboard_shows_stats(self):
        Enrollment.objects.create(student=self.student, course=self.course, grade="A")
        self.client.login(username="the_admin", password="Pass@1234")
        response = self.client.get(reverse("courses:admin_dashboard"))
        self.assertContains(response, "CS401")
        self.assertContains(response, "Total Users")


class MessageStylingTests(TestCase):
    def test_error_messages_use_bootstrap_danger_class(self):
        admin = User.objects.create_user(username="a", password="Pass@1234", role="admin")
        self.client.login(username="a", password="Pass@1234")
        response = self.client.post(reverse("accounts:user_delete", args=[admin.id]), follow=True)
        self.assertContains(response, "alert-danger")
        self.assertNotContains(response, "alert-error")
