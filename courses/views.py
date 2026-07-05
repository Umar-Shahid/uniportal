from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
import json

from accounts.models import Department, User
from audit.models import AuditLog
from audit.utils import log_action
from grades.forms import GradeEntryForm

from .forms import CourseForm, SemesterForm
from .models import Course, CourseMaterial, Enrollment, Semester


def _require_role(role):
    """Returns a decorator that 403s (via redirect) anyone whose role
    doesn't match. Keeps role checks declarative on each view."""
    return user_passes_test(
        lambda u: u.is_authenticated and u.role == role,
        login_url="accounts:login",
    )


# ---------------------------------------------------------------------
# Student module
# ---------------------------------------------------------------------

@login_required
@_require_role("student")
def student_dashboard(request):
    enrollments = (
        Enrollment.objects.filter(student=request.user)
        .select_related("course", "course__semester", "course__department")
    )
    gpa = _calculate_gpa(enrollments)
    active_semester = Semester.objects.filter(is_active=True).first()

    context = {
        "enrollments": enrollments,
        "gpa": gpa,
        "active_semester": active_semester,
        "enrolled_count": enrollments.count(),
    }
    return render(request, "dashboard/student_dashboard.html", context)


@login_required
@_require_role("student")
def course_catalog(request):
    """Shows courses in the active semester(s) with a live seats-available
    counter, and which ones the student is already enrolled in."""
    courses = (
        Course.objects.filter(semester__is_active=True)
        .select_related("department", "semester", "faculty")
        .order_by("code")
    )
    my_course_ids = set(
        Enrollment.objects.filter(student=request.user).values_list("course_id", flat=True)
    )
    return render(
        request,
        "courses/catalog.html",
        {"courses": courses, "my_course_ids": my_course_ids},
    )


@login_required
@_require_role("student")
def enroll_in_course(request, course_id):
    """One-click enrollment. Uses select_for_update so two simultaneous
    requests for the last seat can't both succeed (real seat-limit
    enforcement, not just a UI-level check)."""
    if request.method != "POST":
        return redirect("courses:catalog")

    with transaction.atomic():
        course = get_object_or_404(Course.objects.select_for_update(), pk=course_id)

        if course.is_full:
            messages.error(request, f"{course.code} is full — no seats available.")
            return redirect("courses:catalog")

        enrollment = Enrollment(student=request.user, course=course)
        try:
            enrollment.full_clean()
            enrollment.save()
        except ValidationError as e:
            messages.error(request, " ".join(e.messages))
            return redirect("courses:catalog")
        except IntegrityError:
            messages.error(request, f"You're already enrolled in {course.code}.")
            return redirect("courses:catalog")

    messages.success(request, f"Enrolled in {course.code} — {course.name}.")
    log_action(
        request.user,
        AuditLog.Action.ENROLLMENT,
        detail=f"{request.user.username} enrolled in {course.code} ({course.semester.name}).",
        request=request,
    )
    return redirect("courses:catalog")


@login_required
@_require_role("student")
def transcript(request):
    """Full academic transcript: every course ever taken, grade, and GPA,
    grouped by semester for the enrollment-history-per-semester view."""
    enrollments = (
        Enrollment.objects.filter(student=request.user)
        .select_related("course", "course__semester", "course__department")
        .order_by("-course__semester__start_date", "course__code")
    )

    by_semester = {}
    for e in enrollments:
        by_semester.setdefault(e.course.semester, []).append(e)

    gpa = _calculate_gpa(enrollments)

    return render(
        request,
        "courses/transcript.html",
        {"by_semester": by_semester, "gpa": gpa, "total_courses": enrollments.count()},
    )


def _calculate_gpa(enrollments):
    """Simple credit-weighted GPA over graded enrollments only."""
    total_points = 0.0
    total_credits = 0
    for e in enrollments:
        points = e.grade_points
        if points is not None:
            total_points += points * e.course.credit_hours
            total_credits += e.course.credit_hours
    if total_credits == 0:
        return None
    return round(total_points / total_credits, 2)


# ---------------------------------------------------------------------
# Faculty module
# ---------------------------------------------------------------------

def _course_owned_by(course, user):
    """Faculty may only manage courses they're assigned to teach."""
    return course.faculty_id == user.id


@login_required
@_require_role("faculty")
def faculty_dashboard(request):
    my_courses = (
        Course.objects.filter(faculty=request.user)
        .select_related("semester", "department")
        .order_by("-semester__start_date", "code")
    )
    pending_grades = Enrollment.objects.filter(
        course__faculty=request.user, grade=""
    ).count()
    recent_announcements = (
        request.user.announcements_posted.select_related("course").order_by("-posted_at")[:5]
    )

    context = {
        "my_courses": my_courses,
        "pending_grades": pending_grades,
        "recent_announcements": recent_announcements,
    }
    return render(request, "dashboard/faculty_dashboard.html", context)


@login_required
@_require_role("faculty")
def course_roster(request, course_id):
    """Faculty's view of a single course: roster + grade entry form +
    materials + announcements management, all in one place."""
    course = get_object_or_404(Course, pk=course_id)
    if not _course_owned_by(course, request.user):
        messages.error(request, "You are not assigned to that course.")
        return redirect("courses:faculty_dashboard")

    if request.method == "POST":
        for enrollment in course.enrollments.all():
            field_name = f"grade_{enrollment.id}"
            if field_name in request.POST:
                form = GradeEntryForm({"grade": request.POST[field_name].strip().upper()})
                if not form.is_valid():
                    messages.error(
                        request,
                        f"'{request.POST[field_name]}' is not a valid grade for {enrollment.student.username}.",
                    )
                    continue
                new_grade = form.cleaned_data["grade"]
                if enrollment.grade != new_grade:
                    old_grade = enrollment.grade or "ungraded"
                    enrollment.grade = new_grade
                    enrollment.save(update_fields=["grade"])
                    log_action(
                        request.user,
                        AuditLog.Action.GRADE_CHANGE,
                        detail=(
                            f"{request.user.username} changed {enrollment.student.username}'s "
                            f"grade in {course.code} from {old_grade} to {new_grade or 'ungraded'}."
                        ),
                        request=request,
                    )
        messages.success(request, "Grades updated.")
        return redirect("courses:roster", course_id=course.id)

    roster = course.enrollments.select_related("student").order_by("student__username")
    materials = course.materials.all()
    announcements = course.announcements.all()

    context = {
        "course": course,
        "roster": roster,
        "materials": materials,
        "announcements": announcements,
        "grade_choices": Enrollment.Grade.choices,
    }
    return render(request, "courses/roster.html", context)


@login_required
@_require_role("faculty")
def upload_material(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if not _course_owned_by(course, request.user):
        messages.error(request, "You are not assigned to that course.")
        return redirect("courses:faculty_dashboard")

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        url = request.POST.get("url", "").strip()
        content = request.POST.get("content", "").strip()

        if not title:
            messages.error(request, "A title is required.")
        elif not url and not content:
            messages.error(request, "Provide either a URL or text content.")
        else:
            material = CourseMaterial(
                course=course, title=title, url=url, content=content, uploaded_by=request.user
            )
            try:
                material.full_clean()
                material.save()
                messages.success(request, f"Material '{title}' added.")
            except ValidationError as e:
                messages.error(request, " ".join(e.messages))

    return redirect("courses:roster", course_id=course.id)


# ---------------------------------------------------------------------
# Student-facing: view a single enrolled course's materials + announcements
# ---------------------------------------------------------------------

@login_required
@_require_role("student")
def course_detail(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
    if not enrollment:
        messages.error(request, "You are not enrolled in that course.")
        return redirect("courses:student_dashboard")

    context = {
        "course": course,
        "enrollment": enrollment,
        "materials": course.materials.all(),
        "announcements": course.announcements.all(),
    }
    return render(request, "courses/course_detail_student.html", context)


# ---------------------------------------------------------------------
# Admin module
# ---------------------------------------------------------------------

@login_required
@_require_role("admin")
def admin_dashboard(request):
    total_users = User.objects.count()
    total_courses = Course.objects.count()
    total_enrollments = Enrollment.objects.count()
    recent_logs = AuditLog.objects.select_related("user").order_by("-timestamp")[:10]

    # Enrollment count per course, for the Chart.js bar chart.
    enrollment_by_course = (
        Course.objects.annotate(enrolled=Count("enrollments"))
        .order_by("-enrolled")[:10]
    )
    chart_labels = [c.code for c in enrollment_by_course]
    chart_data = [c.enrolled for c in enrollment_by_course]

    # Grade distribution across all graded enrollments, for the pie chart.
    grade_counts = (
        Enrollment.objects.exclude(grade="")
        .values("grade")
        .annotate(count=Count("id"))
        .order_by("grade")
    )
    grade_labels = [g["grade"] for g in grade_counts]
    grade_data = [g["count"] for g in grade_counts]

    context = {
        "total_users": total_users,
        "total_courses": total_courses,
        "total_enrollments": total_enrollments,
        "recent_logs": recent_logs,
        "chart_labels": json.dumps(chart_labels),
        "chart_data": json.dumps(chart_data),
        "grade_labels": json.dumps(grade_labels),
        "grade_data": json.dumps(grade_data),
    }
    return render(request, "admin_panel/admin_dashboard.html", context)


@login_required
@_require_role("admin")
def semester_list(request):
    semesters = Semester.objects.all()
    if request.method == "POST":
        form = SemesterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Semester saved.")
            return redirect("courses:semester_list")
    else:
        form = SemesterForm()
    return render(request, "admin_panel/semester_list.html", {"semesters": semesters, "form": form})


@login_required
@_require_role("admin")
def semester_delete(request, semester_id):
    semester = get_object_or_404(Semester, pk=semester_id)
    if request.method == "POST":
        name = semester.name
        semester.delete()
        messages.success(request, f"Semester '{name}' deleted.")
    return redirect("courses:semester_list")


@login_required
@_require_role("admin")
def admin_course_list(request):
    courses = Course.objects.select_related("department", "semester", "faculty").order_by(
        "-semester__start_date", "code"
    )
    return render(request, "admin_panel/course_list.html", {"courses": courses})


@login_required
@_require_role("admin")
def admin_course_create(request):
    if request.method == "POST":
        form = CourseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Course created.")
            return redirect("courses:admin_course_list")
    else:
        form = CourseForm()
    return render(request, "admin_panel/course_form.html", {"form": form, "mode": "Create"})


@login_required
@_require_role("admin")
def admin_course_update(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if request.method == "POST":
        form = CourseForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, "Course updated.")
            return redirect("courses:admin_course_list")
    else:
        form = CourseForm(instance=course)
    return render(request, "admin_panel/course_form.html", {"form": form, "mode": "Edit", "course": course})


@login_required
@_require_role("admin")
def admin_course_delete(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if request.method == "POST":
        code = course.code
        course.delete()
        messages.success(request, f"Course '{code}' deleted.")
        return redirect("courses:admin_course_list")
    return render(request, "admin_panel/course_confirm_delete.html", {"course": course})


# ---------------------------------------------------------------------
# Staff module: manage enrollment records, view students, run reports.
# Staff explicitly cannot modify grades (no grade field is ever exposed
# here — that stays exclusive to the faculty roster view).
# ---------------------------------------------------------------------

@login_required
@_require_role("staff")
def staff_dashboard(request):
    total_students = User.objects.filter(role="student").count()
    active_semester = Semester.objects.filter(is_active=True).first()
    pending_departments = Department.objects.count()

    context = {
        "total_students": total_students,
        "active_semester": active_semester,
        "total_departments": pending_departments,
    }
    return render(request, "dashboard/staff_dashboard.html", context)


@login_required
@_require_role("staff")
def staff_student_list(request):
    students = (
        User.objects.filter(role="student")
        .select_related("department")
        .prefetch_related("enrollments__course")
        .order_by("username")
    )
    dept_filter = request.GET.get("department", "")
    if dept_filter:
        students = students.filter(department_id=dept_filter)

    return render(
        request,
        "admin_panel/staff_student_list.html",
        {"students": students, "departments": Department.objects.all(), "dept_filter": dept_filter},
    )


@login_required
@_require_role("staff")
def staff_manage_enrollment(request, student_id):
    """Staff can add or remove a student's enrollment records directly —
    no grade field is ever shown or editable on this page."""
    student = get_object_or_404(User, pk=student_id, role="student")

    if request.method == "POST":
        action = request.POST.get("action")
        course_id = request.POST.get("course_id")
        course = get_object_or_404(Course, pk=course_id)

        if action == "enroll":
            if course.is_full:
                messages.error(request, f"{course.code} is full.")
            else:
                enrollment, created = Enrollment.objects.get_or_create(student=student, course=course)
                if created:
                    log_action(
                        request.user, AuditLog.Action.ENROLLMENT,
                        detail=f"Staff {request.user.username} enrolled {student.username} in {course.code}.",
                        request=request,
                    )
                    messages.success(request, f"Enrolled {student.username} in {course.code}.")
                else:
                    messages.error(request, f"{student.username} is already enrolled in {course.code}.")
        elif action == "withdraw":
            deleted, _ = Enrollment.objects.filter(student=student, course=course).delete()
            if deleted:
                log_action(
                    request.user, AuditLog.Action.ENROLLMENT,
                    detail=f"Staff {request.user.username} withdrew {student.username} from {course.code}.",
                    request=request,
                )
                messages.success(request, f"Withdrew {student.username} from {course.code}.")

        return redirect("courses:staff_manage_enrollment", student_id=student.id)

    current_enrollments = Enrollment.objects.filter(student=student).select_related("course")
    enrolled_course_ids = set(current_enrollments.values_list("course_id", flat=True))
    available_courses = (
        Course.objects.filter(semester__is_active=True)
        .exclude(id__in=enrolled_course_ids)
    )

    context = {
        "student": student,
        "current_enrollments": current_enrollments,
        "available_courses": available_courses,
    }
    return render(request, "admin_panel/staff_manage_enrollment.html", context)


@login_required
@_require_role("staff")
def staff_enrollment_report(request):
    """Enrollment counts grouped by department and semester."""
    report = (
        Course.objects.values("department__code", "semester__name")
        .annotate(total_enrollments=Count("enrollments"))
        .order_by("department__code", "-semester__start_date")
    )
    return render(request, "admin_panel/staff_report.html", {"report": report})
