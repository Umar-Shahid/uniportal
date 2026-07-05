from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect

from courses.models import Course
from .models import Announcement

_is_faculty = user_passes_test(
    lambda u: u.is_authenticated and u.role == "faculty", login_url="accounts:login"
)


@login_required
@_is_faculty
def post_announcement(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    if course.faculty_id != request.user.id:
        messages.error(request, "You are not assigned to that course.")
        return redirect("courses:faculty_dashboard")

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        if not title or not body:
            messages.error(request, "Both a title and message body are required.")
        else:
            Announcement.objects.create(
                course=course, title=title, body=body, posted_by=request.user
            )
            messages.success(request, f"Announcement '{title}' posted to {course.code}.")

    return redirect("courses:roster", course_id=course.id)
