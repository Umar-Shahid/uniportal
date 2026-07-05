"""
Seeds the database with sample departments, semesters, users (one of each
role), courses, enrollments, materials, and an announcement — enough to
demo every dashboard immediately after a fresh deploy.

Usage: python manage.py seed_data [--flush]
"""

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department, User
from announcements.models import Announcement
from courses.models import Course, CourseMaterial, Enrollment, Semester


class Command(BaseCommand):
    help = "Seed the database with demo data for UniPortal."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing demo data before reseeding (idempotent re-run).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            self.stdout.write("Flushing existing data...")
            Enrollment.objects.all().delete()
            CourseMaterial.objects.all().delete()
            Announcement.objects.all().delete()
            Course.objects.all().delete()
            Semester.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            Department.objects.all().delete()

        # --- Superuser / admin (uses SEED_ADMIN_* from settings/.env) ---
        admin, created = User.objects.get_or_create(
            username=settings.SEED_ADMIN_USERNAME,
            defaults={
                "email": settings.SEED_ADMIN_EMAIL,
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password(settings.SEED_ADMIN_PASSWORD)
            admin.save()
            self.stdout.write(self.style.SUCCESS(f"Created admin '{admin.username}'."))

        # --- Departments ---
        cs, _ = Department.objects.get_or_create(code="CS", defaults={"name": "Computer Science"})
        ee, _ = Department.objects.get_or_create(code="EE", defaults={"name": "Electrical Engineering"})

        # --- Semester ---
        semester, _ = Semester.objects.get_or_create(
            name="Fall 2026",
            defaults={"start_date": "2026-09-01", "end_date": "2026-12-20", "is_active": True},
        )

        # --- Users: one of each role, plus a couple more students ---
        def make_user(username, role, department, password="Demo@1234"):
            user, created = User.objects.get_or_create(
                username=username, defaults={"role": role, "department": department}
            )
            if created:
                user.set_password(password)
                user.save()
            return user

        prof_khan = make_user("prof_khan", "faculty", cs)
        prof_ahmed = make_user("prof_ahmed", "faculty", ee)
        office_staff = make_user("office_jane", "staff", None)
        ali = make_user("ali", "student", cs)
        sara = make_user("sara", "student", cs)
        bilal = make_user("bilal", "student", ee)

        # --- Courses ---
        cs401, _ = Course.objects.get_or_create(
            code="CS401", semester=semester,
            defaults={
                "name": "Distributed Systems", "department": cs, "faculty": prof_khan,
                "max_seats": 30, "credit_hours": 3,
            },
        )
        ee301, _ = Course.objects.get_or_create(
            code="EE301", semester=semester,
            defaults={
                "name": "Signals and Systems", "department": ee, "faculty": prof_ahmed,
                "max_seats": 25, "credit_hours": 3,
            },
        )

        # --- Enrollments (with a couple of grades already entered) ---
        Enrollment.objects.get_or_create(student=ali, course=cs401, defaults={"grade": "A"})
        Enrollment.objects.get_or_create(student=sara, course=cs401, defaults={"grade": ""})
        Enrollment.objects.get_or_create(student=bilal, course=ee301, defaults={"grade": "B"})

        # --- Sample material + announcement ---
        CourseMaterial.objects.get_or_create(
            course=cs401, title="Week 1 Slides",
            defaults={"url": "https://example.com/cs401-week1.pdf", "uploaded_by": prof_khan},
        )
        Announcement.objects.get_or_create(
            course=cs401, title="Welcome to CS401",
            defaults={"body": "Syllabus is posted. First assignment due next Friday.", "posted_by": prof_khan},
        )

        self.stdout.write(self.style.SUCCESS("Seed data created successfully."))
        self.stdout.write("")
        self.stdout.write("Demo login credentials (password: Demo@1234, admin uses SEED_ADMIN_PASSWORD):")
        self.stdout.write(f"  Admin:   {admin.username}")
        self.stdout.write("  Faculty: prof_khan / prof_ahmed")
        self.stdout.write("  Student: ali / sara / bilal")
        self.stdout.write("  Staff:   office_jane")
