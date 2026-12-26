from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Customer, RepairJob, Technician, Vehicle


class RepairJobTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("staff", password="test-pass-12345")
        self.client.force_login(self.user)
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer,
            registration="ab12 cde",
            make="Ford",
            model="Focus",
        )
        self.technician = Technician.objects.create(name="Sam Panel", role="Panel")

    def make_job(self, **kwargs):
        defaults = {
            "customer": self.customer,
            "vehicle": self.vehicle,
            "technician": self.technician,
            "booked_in_date": timezone.localdate() - timedelta(days=2),
            "due_date": timezone.localdate() + timedelta(days=2),
        }
        defaults.update(kwargs)
        return RepairJob.objects.create(**defaults)

    def test_registration_is_normalised(self):
        self.assertEqual(self.vehicle.registration, "AB12CDE")

    def test_overdue_open_job(self):
        job = self.make_job(due_date=timezone.localdate() - timedelta(days=1))
        self.assertTrue(job.is_overdue)

    def test_collected_job_is_not_overdue(self):
        job = self.make_job(
            status=RepairJob.Status.COLLECTED,
            due_date=timezone.localdate() - timedelta(days=1),
        )
        self.assertFalse(job.is_overdue)

    def test_dashboard_shows_job(self):
        self.make_job()
        response = self.client.get(reverse("jobs:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AB12CDE")

    def test_create_job(self):
        response = self.client.post(
            reverse("jobs:create"),
            {
                "customer": self.customer.pk,
                "vehicle": self.vehicle.pk,
                "technician": self.technician.pk,
                "status": RepairJob.Status.BOOKED_IN,
                "priority": RepairJob.Priority.NORMAL,
                "booked_in_date": timezone.localdate().isoformat(),
                "due_date": (timezone.localdate() + timedelta(days=3)).isoformat(),
                "insurer": "",
                "claim_reference": "CLM-123",
                "damage_description": "Front bumper damage",
                "notes": "",
            },
        )
        self.assertEqual(RepairJob.objects.count(), 1)
        self.assertRedirects(response, RepairJob.objects.get().get_absolute_url())

    def test_job_rejects_vehicle_for_other_customer(self):
        other = Customer.objects.create(name="Other Customer")
        response = self.client.post(
            reverse("jobs:create"),
            {
                "customer": other.pk,
                "vehicle": self.vehicle.pk,
                "technician": "",
                "status": RepairJob.Status.BOOKED_IN,
                "priority": RepairJob.Priority.NORMAL,
                "booked_in_date": timezone.localdate().isoformat(),
                "due_date": "",
                "insurer": "",
                "claim_reference": "",
                "damage_description": "",
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "does not belong to the selected customer")
        self.assertEqual(RepairJob.objects.count(), 0)


import base64
import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings

from .damage import predict
from .models import CataloguePart, JobPhoto, PaintInfo, PartsOrder, PopNote, SignOff

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII=")


class FullVersionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("michael", "michaeljib87@gmail.com", "test-pass-12345")
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer, registration="AB12CDE", make="Ford",
            model="Focus", colour_code="FWHA")
        self.technician = Technician.objects.create(name="Sam Panel", role="Panel", user=self.user)
        self.job = RepairJob.objects.create(
            customer=self.customer, vehicle=self.vehicle, technician=self.technician)

    def test_login_required(self):
        for name, kwargs in [("jobs:dashboard", {}), ("jobs:list", {}),
                             ("jobs:detail", {"pk": self.job.pk}),
                             ("jobs:parts_queue", {}), ("jobs:pop_notes", {})]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/login/", response.url)

    def test_logged_in_board_and_detail(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("jobs:dashboard")), "AB12CDE")
        detail = self.client.get(reverse("jobs:detail", kwargs={"pk": self.job.pk}))
        self.assertContains(detail, "MIXIT")
        self.assertContains(detail, "Parts catalogue")

    def test_damage_prediction_rules(self):
        result = predict("frontR", "moderate", ["lamp", "adas"])
        names = [p["part"] for p in result["parts"]]
        self.assertIn("Front bumper cover + lower grille", names)
        self.assertIn("Lamp unit (complete)", names)
        self.assertTrue(any("ADAS recalibration" in n for n in result["next_steps"]))

    def test_damage_save_auto_orders_parts(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("jobs:damage", kwargs={"pk": self.job.pk}), {
            "area": "frontR", "severity": "moderate", "visible_damage": ["lamp"],
            "auto_order": "on", "action": "save"})
        self.assertRedirects(response, self.job.get_absolute_url())
        self.assertEqual(self.job.damage_assessments.count(), 1)
        order = PartsOrder.objects.get(job=self.job)
        self.assertTrue(order.lines.filter(part_name__icontains="bumper").exists())
        self.assertFalse(order.lines.filter(status="check_first", part_name__icontains="slam").exists())
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, RepairJob.Status.AWAITING_PARTS)
        self.assertTrue(PopNote.objects.filter(job=self.job).exists())

    def test_catalogue_part_flows_to_parts_queue(self):
        self.client.force_login(self.user)
        self.client.post(reverse("jobs:catalogue", kwargs={"pk": self.job.pk}), {
            "area": "Front bumper", "part_name": "Bumper bracket", "part_number": "1234567",
            "quantity": 2, "price": "24.50", "supplier": "Demo Parts",
            "diagram_ref": "Pos 4", "diagram_url": "", "notes": "", "send_to_parts": "on"})
        part = CataloguePart.objects.get(job=self.job)
        self.assertTrue(part.sent_to_parts)
        line = PartsOrder.objects.get(job=self.job).lines.get()
        self.assertEqual(line.part_number, "1234567")
        self.assertContains(self.client.get(reverse("jobs:parts_queue")), "1234567")

    @override_settings(MEDIA_ROOT="/tmp/mjbodyshop-test-media")
    def test_photo_upload(self):
        self.client.force_login(self.user)
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (4, 4), "blue").save(buf, "PNG")
        upload = SimpleUploadedFile("arrival.png", buf.getvalue(), content_type="image/png")
        response = self.client.post(reverse("jobs:photo_add", kwargs={"pk": self.job.pk}),
                                    {"image": upload, "stage": "arrival", "caption": "Front damage"})
        self.assertEqual(response.status_code, 302)
        photo = JobPhoto.objects.get(job=self.job)
        self.assertEqual(photo.uploaded_by, self.user)
        self.assertTrue(photo.image.name.startswith("job-photos/"))

    def _signoff_data(self, **extra):
        data = {"technician": self.technician.pk, "technician_name": "Sam Panel",
                "notes": "", "signature": "data:image/png;base64," + base64.b64encode(PNG_1PX).decode(),
                "customer_name": "", "customer_signature": "", "supersede_reason": "",
                "move_to_ready": "on"}
        for field in SignOff.CHECKLIST_FIELDS:
            data[field] = "done"
        data.update(extra)
        return data

    def test_signoff_locks_and_moves_to_ready(self):
        self.client.force_login(self.user)
        self.client.post(reverse("jobs:sign_off", kwargs={"pk": self.job.pk}), self._signoff_data())
        signoff = SignOff.objects.get(job=self.job)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, RepairJob.Status.READY)
        with self.assertRaises(Exception):
            signoff.notes = "changed"
            signoff.save()
        # Replacing without a reason is refused; with a reason history is kept.
        self.client.post(reverse("jobs:sign_off", kwargs={"pk": self.job.pk}), self._signoff_data())
        self.assertEqual(SignOff.objects.filter(job=self.job).count(), 1)
        self.client.post(reverse("jobs:sign_off", kwargs={"pk": self.job.pk}),
                         self._signoff_data(supersede_reason="Customer queried valet"))
        self.assertEqual(SignOff.objects.filter(job=self.job).count(), 2)
        self.assertEqual(SignOff.objects.filter(job=self.job, is_current=True).count(), 1)

    def test_pop_note_seen_tracking(self):
        other = User.objects.create_user("priya", password="test-pass-12345")
        note = PopNote.objects.create(title="Parts arrived", job=self.job)
        self.client.force_login(other)
        self.assertContains(self.client.get(reverse("jobs:pop_notes")), "Parts arrived")
        self.client.post(reverse("jobs:pop_note_seen", kwargs={"pk": note.pk}))
        self.assertIn(other, note.seen_by.all())

    def test_superuser_admin_access(self):
        admin_user = User.objects.create_superuser("boss", "boss@example.com", "test-pass-12345")
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertEqual(self.client.get("/admin/jobs/repairjob/").status_code, 200)

    def test_setup_roles_creates_groups_no_password(self):
        from django.contrib.auth.models import Group
        from django.core.management import call_command
        call_command("setup_roles")
        self.assertEqual(
            set(Group.objects.values_list("name", flat=True)),
            {"Manager", "Technician", "Paint", "Parts", "Reception"})


class SprayGlassesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("painter", password="test-pass-12345")
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer, registration="AB12CDE", make="Ford",
            model="Focus", colour="Deep Blue", colour_code="FWHA")
        self.job = RepairJob.objects.create(customer=self.customer, vehicle=self.vehicle)

    def test_spray_glasses_login_required(self):
        for name, kwargs in [("jobs:spray_glasses", {"pk": self.job.pk}),
                             ("jobs:spray_glasses_demo", {})]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/login/", response.url)

    def test_spray_glasses_shows_job_paint_info(self):
        PaintInfo.objects.create(
            job=self.job, colour_code="FWHA", colour_name="Deep Blue Pearl",
            finish="pearl", sikkens_variant="Bluer variant",
            mixit_formula="FWHA-2", mixit_variant="Variant 2",
            blend_panels="Blend into rear door")
        self.client.force_login(self.user)
        response = self.client.get(reverse("jobs:spray_glasses", kwargs={"pk": self.job.pk}))
        self.assertEqual(response.status_code, 200)
        for text in ["AB12CDE", "FWHA", "Deep Blue Pearl", "Bluer variant",
                     "FWHA-2", "Variant 2", "Blend into rear door",
                     "Sikkens Autowave 2.0", "Dent detector", "Glasses coach",
                     "camera/sensors"]:
            self.assertContains(response, text)
        self.assertFalse(response.context["is_demo_paint"])

    def test_spray_glasses_demo_fallback_labelled(self):
        self.vehicle.colour = ""
        self.vehicle.colour_code = ""
        self.vehicle.save()
        self.client.force_login(self.user)
        response = self.client.get(reverse("jobs:spray_glasses", kwargs={"pk": self.job.pk}))
        self.assertTrue(response.context["is_demo_paint"])
        self.assertContains(response, "Demo job")
        demo = self.client.get(reverse("jobs:spray_glasses_demo"))
        self.assertContains(demo, "Deep Blue Pearl")

    def test_spray_glasses_linked_from_job_and_paint_list(self):
        self.job.status = RepairJob.Status.PAINT
        self.job.save()
        self.client.force_login(self.user)
        url = reverse("jobs:spray_glasses", kwargs={"pk": self.job.pk})
        self.assertContains(self.client.get(self.job.get_absolute_url()), url)
        self.assertContains(self.client.get(reverse("jobs:paint_list")), url)
