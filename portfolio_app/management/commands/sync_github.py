from django.core.management.base import BaseCommand

from portfolio_app.github_sync import sync_projects


class Command(BaseCommand):
    help = "Sync public repositories from the configured GitHub user into the database."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Sync even if the last sync is fresh.")
        parser.add_argument("--username", default=None, help="Override GITHUB_USERNAME.")

    def handle(self, *args, **options):
        count = sync_projects(username=options["username"], force=options["force"])
        if count:
            self.stdout.write(self.style.SUCCESS(f"Synced {count} repositories."))
        else:
            self.stdout.write("Projects are already fresh. Use --force to sync now.")
