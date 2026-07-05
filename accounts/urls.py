from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.UniPortalLoginView.as_view(), name="login"),
    path("logout/", views.UniPortalLogoutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard_router, name="dashboard_router"),

    # Admin: user management
    path("admin/users/", views.user_list, name="user_list"),
    path("admin/users/new/", views.user_create, name="user_create"),
    path("admin/users/<int:user_id>/edit/", views.user_update, name="user_update"),
    path("admin/users/<int:user_id>/delete/", views.user_delete, name="user_delete"),

    # Admin: department management
    path("admin/departments/", views.department_list, name="department_list"),
    path("admin/departments/<int:department_id>/delete/", views.department_delete, name="department_delete"),
]
