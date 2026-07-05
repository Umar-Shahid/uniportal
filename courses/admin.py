from django.contrib import admin

from .models import Course, CourseMaterial, Enrollment, Semester


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ("name", "start_date", "end_date", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)
    ordering = ("-start_date",)


class EnrollmentInline(admin.TabularInline):
    """Lets an admin see/edit a course's roster directly from the Course
    page instead of hunting through the separate Enrollment list."""

    model = Enrollment
    extra = 0
    fields = ("student", "grade", "enrolled_at")
    readonly_fields = ("enrolled_at",)
    autocomplete_fields = ("student",)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "department",
        "semester",
        "faculty",
        "seats_taken",
        "max_seats",
        "credit_hours",
    )
    list_filter = ("department", "semester", "credit_hours")
    search_fields = ("code", "name", "faculty__username", "faculty__first_name", "faculty__last_name")
    autocomplete_fields = ("faculty",)
    inlines = [EnrollmentInline]

    @admin.display(description="Seats filled")
    def seats_taken(self, obj):
        return f"{obj.seats_taken}/{obj.max_seats}"


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "grade", "enrolled_at")
    list_filter = ("grade", "course__semester", "course__department")
    search_fields = (
        "student__username",
        "student__first_name",
        "student__last_name",
        "course__code",
        "course__name",
    )
    autocomplete_fields = ("student", "course")


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "uploaded_by", "uploaded_at")
    list_filter = ("course__semester", "course__department")
    search_fields = ("title", "content", "course__code", "course__name")
    autocomplete_fields = ("course", "uploaded_by")
