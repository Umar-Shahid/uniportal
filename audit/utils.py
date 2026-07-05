from .models import AuditLog


def get_client_ip(request):
    """Handles the common case of being behind a proxy (Railway/Render),
    where the real client IP is in X-Forwarded-For rather than REMOTE_ADDR."""
    if request is None:
        return None
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_action(user, action, detail="", request=None):
    """Central helper for writing an AuditLog row. Call this from anywhere
    an auditable action happens instead of creating AuditLog objects
    directly, so IP capture stays consistent."""
    AuditLog.objects.create(
        user=user,
        action=action,
        detail=detail,
        ip_address=get_client_ip(request),
    )
