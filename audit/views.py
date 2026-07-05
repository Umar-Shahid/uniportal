from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render

from .models import AuditLog

_is_admin = user_passes_test(
    lambda u: u.is_authenticated and u.role == "admin", login_url="accounts:login"
)


@login_required
@_is_admin
def audit_log_viewer(request):
    logs = AuditLog.objects.select_related("user").order_by("-timestamp")
    action_filter = request.GET.get("action", "")
    if action_filter:
        logs = logs.filter(action=action_filter)
    return render(
        request,
        "admin_panel/audit_log.html",
        {"logs": logs[:200], "action_choices": AuditLog.Action.choices, "action_filter": action_filter},
    )
