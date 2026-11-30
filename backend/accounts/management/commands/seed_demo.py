from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.demo import PASSWORD, USERS, reset_user


class Command(BaseCommand):
    help = "Create or reset the demo users (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("seed_demo runs only with DJANGO_DEBUG=true.")
        for data in USERS:
            user = reset_user(data)
            self.stdout.write(f"{user.email} / {PASSWORD}")
