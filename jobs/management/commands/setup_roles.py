from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ROLES = {
    "Manager": "__all__",
    "Technician": ["view", "add", "change"],
    "Paint": ["view", "add", "change"],
    "Parts": ["view", "add", "change"],
    "Reception": ["view", "add", "change"],
}


class Command(BaseCommand):
    help = ("Create staff role groups (Manager, Technician, Paint, Parts, Reception). "
            "Does not create any user or password. Michael creates his own superuser "
            "with: python manage.py createsuperuser --username michael --email michaeljib87@gmail.com")

    def handle(self, *args, **options):
        perms = Permission.objects.filter(content_type__app_label="jobs")
        for name, actions in ROLES.items():
            group, _ = Group.objects.get_or_create(name=name)
            if actions == "__all__":
                group.permissions.set(perms)
            else:
                group.permissions.set(
                    p for p in perms if p.codename.split("_")[0] in actions)
            self.stdout.write(f"Group ready: {name}")
        self.stdout.write(self.style.SUCCESS(
            "Roles ready. No user/password created. Create your superuser with:\n"
            "  python manage.py createsuperuser --username michael --email michaeljib87@gmail.com"))
