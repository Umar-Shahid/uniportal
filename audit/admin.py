from django.contrib import admin

from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "action", "detail", "ip_address")
    list_filter = ("action",)
    search_fields = ("user__username", "detail", "ip_address")
    ordering = ("-timestamp",)
    readonly_fields = ("user", "action", "detail", "timestamp", "ip_address")

    def has_add_permission(self, request):
        # Audit logs are only ever written by the system, never by hand.
        return False

    def has_change_permission(self, request, obj=None):
        return False
