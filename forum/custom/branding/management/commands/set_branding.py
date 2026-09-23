from django.core.management.base import BaseCommand
from misago.conf.models import Setting

class Command(BaseCommand):
    help = "Sets the forum's branding name (forum_name setting)"

    def add_arguments(self, parser):
        parser.add_argument("name", type=str)

    def handle(self, *args, **options):
        setting = Setting.objects.get(setting="forum_name")
        setting.dry_value = options["name"]
        setting.save()
        self.stdout.write(self.style.SUCCESS(f"Forum name set to: {options['name']}"))