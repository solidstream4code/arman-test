"""Create a superuser from environment variables if it doesn't already exist.

Idempotent and safe to run on every boot. Reads:
    DJANGO_SUPERUSER_USERNAME, DJANGO_SUPERUSER_PASSWORD (or DJANGO_SUPERUSER_PASSWORD_FILE),
    DJANGO_SUPERUSER_EMAIL
If username/password aren't set, it does nothing.
"""
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from config.env import secret


class Command(BaseCommand):
    help = "Create a superuser from env vars if missing (idempotent)."

    def handle(self, *args, **options):
        User = get_user_model()
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        password = secret("DJANGO_SUPERUSER_PASSWORD")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
        if not username or not password:
            self.stdout.write("DJANGO_SUPERUSER_* not set; skipping admin bootstrap.")
            return
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"Admin '{username}' already exists.")
            return
        User.objects.create_superuser(username, email, password)
        self.stdout.write(self.style.SUCCESS(f"Created admin '{username}'."))
