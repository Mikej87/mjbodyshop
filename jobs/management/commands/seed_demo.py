from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs.models import (
    Customer, PaintInfo, PartsDatabaseEntry, PopNote, RepairJob, Technician, Vehicle,
)


class Command(BaseCommand):
    help = "Add fictional demo jobs (clearly labelled DEMO). Creates no user or password."

    def handle(self, *args, **options):
        today = timezone.localdate()
        panel, _ = Technician.objects.get_or_create(
            name="Sam Panel", defaults={"role": "Panel"}
        )
        paint, _ = Technician.objects.get_or_create(
            name="Priya Paint", defaults={"role": "Paint"}
        )
        examples = [
            ("Alex Example", "AB12CDE", "Ford", "Focus", RepairJob.Status.BOOKED_IN, panel, 4),
            ("Jordan Sample", "XY34ZAB", "Volkswagen", "Golf", RepairJob.Status.AWAITING_PARTS, panel, 1),
            ("Taylor Demo", "CD56EFG", "Toyota", "Yaris", RepairJob.Status.PAINT, paint, 0),
            ("Morgan Test", "GH78JKL", "Nissan", "Qashqai", RepairJob.Status.READY, paint, -1),
        ]
        created = 0
        for name, reg, make, model, status, technician, due_offset in examples:
            customer, _ = Customer.objects.get_or_create(name=name)
            vehicle, _ = Vehicle.objects.get_or_create(
                registration=reg,
                defaults={"customer": customer, "make": make, "model": model, "colour_code": "DEMO-CODE"},
            )
            _, was_created = RepairJob.objects.get_or_create(
                vehicle=vehicle,
                claim_reference=f"DEMO-{reg}",
                defaults={
                    "customer": customer,
                    "technician": technician,
                    "status": status,
                    "booked_in_date": today - timedelta(days=3),
                    "due_date": today + timedelta(days=due_offset),
                    "damage_description": "Fictional demo damage description.",
                    # Demo paint job is already over its 90-min designated
                    # time, so the whistle/timer shows on first open.
                    "stage_started_at": timezone.now() - timedelta(
                        minutes=125 if status == RepairJob.Status.PAINT else 20),
                },
            )
            created += int(was_created)
        # Paint info + a welcome pop note on the first demo job.
        first = RepairJob.objects.filter(claim_reference__startswith="DEMO-").first()
        if first:
            PaintInfo.objects.get_or_create(job=first, defaults={
                "colour_code": "DEMO-CODE", "colour_name": "Demo Blue",
                "finish": "metallic", "sikkens_variant": "Demo variant — check MIXIT"})
            PopNote.objects.get_or_create(
                title="Welcome to MJBodyshop (demo data)",
                defaults={"body": "Fictional demo jobs only. Log in as your superuser to add real jobs.",
                          "created_by_name": "Demo"})
        # Clearly-labelled demo parts-database entries (fictional numbers).
        for make, model, area, name, number in [
            ("Ford", "Focus", "Front bumper", "Demo bumper bracket", "DEMO-FOCUS-001"),
            ("Volkswagen", "Golf", "Front door", "Demo door handle", "DEMO-GOLF-001"),
        ]:
            PartsDatabaseEntry.objects.get_or_create(
                make=make, model=model, part_number=number,
                defaults={"area": area, "part_name": name,
                          "source": PartsDatabaseEntry.Source.DEMO,
                          "notes": "Fictional demo entry — not a real OEM part number."})
        self.stdout.write(self.style.SUCCESS(f"Demo data ready ({created} new jobs). No user/password created."))
