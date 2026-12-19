from django.db import models


class Project(models.Model):
    """A GitHub repository shown on the portfolio."""

    name = models.CharField(max_length=200)
    repo_name = models.CharField(max_length=200, unique=True, null=True, blank=True)
    url = models.URLField(help_text="GitHub repository URL")
    homepage = models.URLField(blank=True, help_text="Live demo URL")
    description = models.TextField(blank=True)
    language = models.CharField(max_length=60, blank=True)
    topics = models.JSONField(default=list, blank=True)
    stars = models.IntegerField(default=0)
    forks = models.IntegerField(default=0)
    pushed_at = models.DateTimeField(null=True, blank=True)
    is_featured = models.BooleanField(default=False)
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_featured", "-pushed_at", "name"]

    def __str__(self):
        return self.name

    @property
    def display_name(self):
        """Turn 'kegit_blog_app' or 'R-project' into a readable title."""
        return self.name.replace("_", " ").replace("-", " ").strip()
