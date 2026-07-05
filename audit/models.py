from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """Records every login, logout, grade change, and enrollment action
    across the system, with who did it and when."""

    class Action(models.TextChoices):
        LOGIN = "LOGIN", "Login"
        LOGOUT = "LOGOUT", "Logout"
        GRADE_CHANGE = "GRADE_CHANGE", "Grade Change"
        ENROLLMENT = "ENROLLMENT", "Enrollment"
        USER_CREATED = "USER_CREATED", "User Created"
        USER_UPDATED = "USER_UPDATED", "User Updated"
        USER_DELETED = "USER_DELETED", "User Deleted"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    detail = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        who = self.user.username if self.user else "unknown user"
        return f"[{self.timestamp:%Y-%m-%d %H:%M}] {who} — {self.get_action_display()}"
