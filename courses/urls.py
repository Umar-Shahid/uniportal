from django.urls import path

from . import views

app_name = "courses"

urlpatterns = [
    # Student
    path("student/", views.student_dashboard, name="student_dashboard"),
    path("catalog/", views.course_catalog, name="catalog"),
    path("enroll/<int:course_id>/", views.enroll_in_course, name="enroll"),
    path("transcript/", views.transcript, name="transcript"),
    path("my-course/<int:course_id>/", views.course_detail, name="course_detail"),

    # Faculty
    path("faculty/", views.faculty_dashboard, name="faculty_dashboard"),
    path("faculty/course/<int:course_id>/", views.course_roster, name="roster"),
    path("faculty/course/<int:course_id>/materials/", views.upload_material, name="upload_material"),

    # Admin
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin/semesters/", views.semester_list, name="semester_list"),
    path("admin/semesters/<int:semester_id>/delete/", views.semester_delete, name="semester_delete"),
    path("admin/courses/", views.admin_course_list, name="admin_course_list"),
    path("admin/courses/new/", views.admin_course_create, name="admin_course_create"),
    path("admin/courses/<int:course_id>/edit/", views.admin_course_update, name="admin_course_update"),
    path("admin/courses/<int:course_id>/delete/", views.admin_course_delete, name="admin_course_delete"),

    # Staff
    path("staff/", views.staff_dashboard, name="staff_dashboard"),
    path("staff/students/", views.staff_student_list, name="staff_student_list"),
    path("staff/students/<int:student_id>/enrollment/", views.staff_manage_enrollment, name="staff_manage_enrollment"),
    path("staff/report/", views.staff_enrollment_report, name="staff_report"),
]
