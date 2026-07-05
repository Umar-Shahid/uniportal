from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.dispatch import receiver

from .models import AuditLog
from .utils import log_action


@receiver(user_logged_in)
def log_login(sender, request, user, **kwargs):
    log_action(user, AuditLog.Action.LOGIN, detail=f"{user.username} logged in.", request=request)


@receiver(user_logged_out)
def log_logout(sender, request, user, **kwargs):
    if user is not None:
        log_action(user, AuditLog.Action.LOGOUT, detail=f"{user.username} logged out.", request=request)
