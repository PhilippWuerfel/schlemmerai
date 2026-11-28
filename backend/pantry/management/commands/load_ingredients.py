from django.core.management.base import BaseCommand

from pantry.catalog import DATA, load_ingredients


class Command(BaseCommand):
    help = f"Replace the ingredient suggestions with the entries of {DATA.name}."

    def handle(self, *args, **options):
        count = load_ingredients()
        self.stdout.write(f"Loaded {count} ingredients.")
