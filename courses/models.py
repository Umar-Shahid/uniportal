from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from accounts.models import Department


class Semester(models.Model):
    """An academic term, e.g. 'Fall 2025'. Courses belong to exactly one
    semester; only one semester should typically be marked `is_active`."""

    name = models.CharField(
        max_length=50,
        unique=True,
        help_text="e.g. 'Fall 2025', 'Spring 2026'.",
    )
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(
        default=False,
        help_text="Only one semester should be active at a time — the one "
        "students currently register courses in.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-start_date"]

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError("End date must be after start date.")

    def __str__(self):
        return self.name


class Course(models.Model):
    """A single course offering, tied to a department, a semester, and the
    faculty member teaching it."""

    code = models.CharField(
        max_length=20,
        help_text="e.g. CS401.",
    )
    name = models.CharField(max_length=200)
    department = models.ForeignKey(
        Department, on_delete=models.PROTECT, related_name="courses"
    )
    semester = models.ForeignKey(
        Semester, on_delete=models.PROTECT, related_name="courses"
    )
    faculty = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="courses_taught",
        limit_choices_to={"role": "faculty"},
        help_text="Faculty member assigned to teach this course.",
    )
    max_seats = models.PositiveIntegerField(default=30)
    credit_hours = models.PositiveSmallIntegerField(default=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["semester", "code"]
        unique_together = [("code", "semester")]
        constraints = [
            models.UniqueConstraint(
                fields=["code", "semester"], name="unique_course_code_per_semester"
            )
        ]

    def __str__(self):
        return f"{self.code} — {self.name} ({self.semester})"

    @property
    def seats_taken(self):
        return self.enrollments.count()

    @property
    def seats_available(self):
        return max(self.max_seats - self.seats_taken, 0)

    @property
    def is_full(self):
        return self.seats_available <= 0


class Enrollment(models.Model):
    """A student's registration in a course, and — once assigned — their
    grade for it. `unique_together` prevents duplicate enrollments."""

    class Grade(models.TextChoices):
        A = "A", "A"
        B = "B", "B"
        C = "C", "C"
        D = "D", "D"
        F = "F", "F"
        # Left ungraded until faculty enters a grade.
        NONE = "", "Not graded yet"

    # Numeric GPA points per letter grade, used for transcript GPA calculation.
    GRADE_POINTS = {
        "A": 4.0,
        "B": 3.0,
        "C": 2.0,
        "D": 1.0,
        "F": 0.0,
    }

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        limit_choices_to={"role": "student"},
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="enrollments"
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)
    grade = models.CharField(
        max_length=1,
        choices=Grade.choices,
        blank=True,
        default="",
        help_text="Left blank until faculty enters a grade.",
    )

    class Meta:
        ordering = ["-enrolled_at"]
        unique_together = [("student", "course")]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course"], name="unique_student_per_course"
            )
        ]

    def clean(self):
        # Enforce seat-limit at the model level too (views will also check
        # this before showing the registration button, but this protects
        # against race conditions / direct admin edits).
        if self._state.adding and self.course_id:
            if self.course.is_full:
                raise ValidationError(
                    f"{self.course} has no available seats."
                )

    def __str__(self):
        grade_display = self.grade or "ungraded"
        return f"{self.student} → {self.course} [{grade_display}]"

    @property
    def grade_points(self):
        return self.GRADE_POINTS.get(self.grade)


class CourseMaterial(models.Model):
    """A single piece of course material a faculty member has posted —
    either a URL (e.g. a reading link) or a plain-text description/notes.
    At least one of the two must be provided."""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="materials"
    )
    title = models.CharField(max_length=200)
    url = models.URLField(blank=True)
    content = models.TextField(
        blank=True, help_text="Plain-text notes/description, if not linking to a URL."
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="materials_uploaded",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def clean(self):
        if not self.url and not self.content:
            raise ValidationError("Provide either a URL or text content for this material.")

    def __str__(self):
        return f"{self.title} ({self.course.code})"
