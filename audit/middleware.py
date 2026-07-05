"""
audit.middleware
-----------------
NOTE: This is a minimal stub created during project setup (Build Step 1) so
that `MIDDLEWARE` in settings.py resolves and `manage.py runserver` /
`manage.py check` work immediately. The full implementation — writing
LOGIN / LOGOUT / GRADE_CHANGE / ENROLLMENT rows to the AuditLog model with
IP address capture — is added in the "Admin dashboard + audit log" build
step, once the AuditLog model exists.

For now this middleware only does one job: enforce the 30-minute
inactivity session timeout described in the spec, by resetting the
session expiry on every authenticated request.
"""

from django.conf import settings


class SessionTimeoutMiddleware:
    """Resets the session's expiry on every authenticated request so that
    a session only expires after N minutes of *inactivity*, not N minutes
    after login."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.timeout_seconds = getattr(settings, "SESSION_TIMEOUT_MINUTES", 30) * 60

    def __call__(self, request):
        if request.user.is_authenticated:
            request.session.set_expiry(self.timeout_seconds)
        return self.get_response(request)
