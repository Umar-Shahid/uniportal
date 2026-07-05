from django.contrib import admin

from .models import Announcement


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "posted_by", "posted_at")
    list_filter = ("course__semester", "course__department")
    search_fields = ("title", "body", "course__code", "course__name")
    autocomplete_fields = ("course", "posted_by")
