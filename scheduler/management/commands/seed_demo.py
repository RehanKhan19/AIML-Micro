from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from scheduler.management.demo.allocations import create_allocations


class Command(BaseCommand):
    help = "Seed demo data, sample constraints, and a demo user for the College Timetable Generator."

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        user, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@college.edu", "is_staff": True, "is_superuser": True},
        )
        if created:
            user.set_password("admin123")
            user.save()
            self.stdout.write(self.style.SUCCESS("Created demo user: admin / admin123"))
        else:
            self.stdout.write("Demo user 'admin' already exists.")

        create_allocations()
        self.stdout.write(self.style.SUCCESS("Demo data and sample constraints seeded successfully!"))
