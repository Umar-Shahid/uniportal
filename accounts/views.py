from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render

from audit.models import AuditLog
from audit.utils import log_action

from .forms import AdminUserCreateForm, AdminUserUpdateForm, DepartmentForm, StyledAuthenticationForm
from .models import Department, User


class UniPortalLoginView(auth_views.LoginView):
    template_name = "accounts/login.html"
    authentication_form = StyledAuthenticationForm
    redirect_authenticated_user = True


class UniPortalLogoutView(auth_views.LogoutView):
    next_page = "accounts:login"


@login_required
def dashboard_router(request):
    """Every role logs in through the same URL; this sends each user to
    their own dashboard so templates/urls stay cleanly separated per role."""
    role = request.user.role
    if role == "student":
        return redirect("courses:student_dashboard")
    if role == "faculty":
        return redirect("courses:faculty_dashboard")
    if role == "admin":
        return redirect("courses:admin_dashboard")
    if role == "staff":
        return redirect("courses:staff_dashboard")
    return redirect("accounts:login")


_is_admin = user_passes_test(
    lambda u: u.is_authenticated and u.role == "admin", login_url="accounts:login"
)


# ---------------------------------------------------------------------
# Admin: User management CRUD
# ---------------------------------------------------------------------

@login_required
@_is_admin
def user_list(request):
    users = User.objects.select_related("department").order_by("-date_joined")
    role_filter = request.GET.get("role", "")
    if role_filter:
        users = users.filter(role=role_filter)
    return render(
        request,
        "admin_panel/user_list.html",
        {"users": users, "role_choices": User.Role.choices, "role_filter": role_filter},
    )


@login_required
@_is_admin
def user_create(request):
    if request.method == "POST":
        form = AdminUserCreateForm(request.POST)
        if form.is_valid():
            new_user = form.save()
            log_action(
                request.user, AuditLog.Action.USER_CREATED,
                detail=f"{request.user.username} created user {new_user.username} ({new_user.role}).",
                request=request,
            )
            messages.success(request, f"User '{new_user.username}' created.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserCreateForm()
    return render(request, "admin_panel/user_form.html", {"form": form, "mode": "Create"})


@login_required
@_is_admin
def user_update(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if request.method == "POST":
        form = AdminUserUpdateForm(request.POST, instance=target)
        if form.is_valid():
            form.save()
            log_action(
                request.user, AuditLog.Action.USER_UPDATED,
                detail=f"{request.user.username} updated user {target.username}.",
                request=request,
            )
            messages.success(request, f"User '{target.username}' updated.")
            return redirect("accounts:user_list")
    else:
        form = AdminUserUpdateForm(instance=target)
    return render(request, "admin_panel/user_form.html", {"form": form, "mode": "Edit", "target": target})


@login_required
@_is_admin
def user_delete(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target.id == request.user.id:
        messages.error(request, "You can't delete your own account.")
        return redirect("accounts:user_list")

    if request.method == "POST":
        username = target.username
        target.delete()
        log_action(
            request.user, AuditLog.Action.USER_DELETED,
            detail=f"{request.user.username} deleted user {username}.",
            request=request,
        )
        messages.success(request, f"User '{username}' deleted.")
        return redirect("accounts:user_list")

    return render(request, "admin_panel/user_confirm_delete.html", {"target": target})


# ---------------------------------------------------------------------
# Admin: Department management
# ---------------------------------------------------------------------

@login_required
@_is_admin
def department_list(request):
    departments = Department.objects.all()
    if request.method == "POST":
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Department added.")
            return redirect("accounts:department_list")
    else:
        form = DepartmentForm()
    return render(request, "admin_panel/department_list.html", {"departments": departments, "form": form})


@login_required
@_is_admin
def department_delete(request, department_id):
    department = get_object_or_404(Department, pk=department_id)
    if request.method == "POST":
        name = department.name
        department.delete()
        messages.success(request, f"Department '{name}' deleted.")
    return redirect("accounts:department_list")
