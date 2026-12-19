from django.contrib import admin, messages

from .github_sync import sync_projects
from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "language", "homepage", "is_featured", "is_hidden", "pushed_at")
    list_filter = ("language", "is_featured", "is_hidden")
    search_fields = ("name", "description", "topics")
    actions = ["sync_from_github", "mark_featured", "mark_hidden"]

    @admin.action(description="Sync projects from GitHub")
    def sync_from_github(self, request, queryset):
        try:
            count = sync_projects(force=True)
            self.message_user(request, f"Synced {count} repositories from GitHub.", messages.SUCCESS)
        except Exception as exc:
            self.message_user(request, f"Sync failed: {exc}", messages.ERROR)

    @admin.action(description="Mark selected as featured")
    def mark_featured(self, request, queryset):
        queryset.update(is_featured=True)

    @admin.action(description="Hide selected")
    def mark_hidden(self, request, queryset):
        queryset.update(is_hidden=True)
