from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


class Department(models.Model):
    """An academic department, e.g. Computer Science (CS)."""

    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(
        max_length=10,
        unique=True,
        help_text="Short department code, e.g. CS, EE, ME.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.code} — {self.name}"


class User(AbstractUser):
    """
    UniPortal's custom user model. Extends Django's AbstractUser and adds
    a `role` field that drives role-based access control (RBAC) throughout
    the app, plus a department affiliation and phone number.
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        FACULTY = "faculty", "Faculty"
        STUDENT = "student", "Student"
        STAFF = "staff", "Staff"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text="Determines dashboard, permissions, and navigation shown to this user.",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
        help_text="Department this user belongs to (optional for admins).",
    )

    phone_validator = RegexValidator(
        regex=r"^\+?[0-9\-\s]{7,20}$",
        message="Enter a valid phone number.",
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        validators=[phone_validator],
    )

    # `date_joined` already exists on AbstractUser (auto-set at creation).

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        full_name = self.get_full_name()
        label = full_name if full_name else self.username
        return f"{label} ({self.get_role_display()})"

    # --- Convenience role-check helpers, used throughout views/templates ---
    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN

    @property
    def is_faculty_role(self):
        return self.role == self.Role.FACULTY

    @property
    def is_student_role(self):
        return self.role == self.Role.STUDENT

    @property
    def is_staff_role(self):
        return self.role == self.Role.STAFF
