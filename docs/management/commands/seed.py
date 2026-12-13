from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    def handle(self, *args, **options):
        for name in ("alice", "bob", "carol"):
            user, _ = User.objects.get_or_create(username=name)
            user.set_password("demo12345")
            user.save()
        self.stdout.write("Seeded alice, bob, carol (password demo12345)")
