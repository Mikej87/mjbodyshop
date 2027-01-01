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


from .models import PartsDatabaseEntry, PartsOrderLine


class PartsDatabaseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("parts", password="test-pass-12345")
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer, registration="AB12CDE", make="Ford",
            model="Focus", year=2019, vin="DEMO-VIN-123")
        self.job = RepairJob.objects.create(customer=self.customer, vehicle=self.vehicle)

    def catalogue_post(self, **extra):
        data = {"area": "Front bumper", "part_name": "Bumper bracket",
                "part_number": "DEMO-123", "quantity": 1, "price": "24.50",
                "supplier": "Demo Parts", "diagram_ref": "", "diagram_url": "",
                "notes": "", "send_to_parts": "on", "save_to_database": "on",
                "database_source": "supplier_invoice"}
        data.update(extra)
        return self.client.post(reverse("jobs:catalogue", kwargs={"pk": self.job.pk}), data)

    def test_login_required(self):
        entry = PartsDatabaseEntry.objects.create(
            make="Ford", model="Focus", part_name="Bracket", part_number="DEMO-1")
        for name, kwargs in [("jobs:parts_database", {}),
                             ("jobs:parts_database_add", {}),
                             ("jobs:parts_database_edit", {"pk": entry.pk}),
                             ("jobs:parts_database_delete", {"pk": entry.pk})]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/login/", response.url)
        response = self.client.post(
            reverse("jobs:parts_database_add_to_job",
                    kwargs={"pk": self.job.pk, "entry_pk": entry.pk}))
        self.assertEqual(response.status_code, 302)

    def test_catalogue_save_learns_and_upserts(self):
        self.client.force_login(self.user)
        self.catalogue_post()
        entry = PartsDatabaseEntry.objects.get()
        self.assertEqual((entry.make, entry.model, entry.year_from, entry.year_to),
                         ("Ford", "Focus", 2019, 2019))
        self.assertEqual(entry.times_confirmed, 1)
        self.assertEqual(entry.source, "supplier_invoice")
        self.assertEqual(entry.last_confirmed_by, self.user)
        # Same part confirmed again on a different year car: one entry,
        # count up, year range widened (case-insensitive key).
        other_vehicle = Vehicle.objects.create(
            customer=self.customer, registration="XY34ZAB", make="ford",
            model="focus", year=2021)
        other_job = RepairJob.objects.create(customer=self.customer, vehicle=other_vehicle)
        self.client.post(reverse("jobs:catalogue", kwargs={"pk": other_job.pk}), {
            "area": "Front bumper", "part_name": "Bumper bracket",
            "part_number": "demo-123", "quantity": 1, "price": "", "supplier": "",
            "diagram_ref": "", "diagram_url": "", "notes": "",
            "save_to_database": "on", "database_source": "part_itself"})
        self.assertEqual(PartsDatabaseEntry.objects.count(), 1)
        entry.refresh_from_db()
        self.assertEqual(entry.times_confirmed, 2)
        self.assertEqual((entry.year_from, entry.year_to), (2019, 2021))

    def test_no_part_number_learns_nothing(self):
        self.assertIsNone(PartsDatabaseEntry.record_confirmed(
            vehicle=self.vehicle, part_name="Mystery part", part_number="  "))
        self.assertEqual(PartsDatabaseEntry.objects.count(), 0)

    def test_parts_line_update_learns_once(self):
        self.client.force_login(self.user)
        order = PartsOrder.objects.create(job=self.job, source="Manual")
        line = PartsOrderLine.objects.create(order=order, part_name="Headlamp")
        url = reverse("jobs:parts_line_update", kwargs={"pk": line.pk})
        data = {"part_name": "Headlamp", "part_number": "DEMO-LAMP-1", "quantity": 1,
                "price": "", "supplier": "Demo Parts", "eta": "", "status": "ordered",
                "diagram_ref": "", "notes": ""}
        self.client.post(url, data)
        entry = PartsDatabaseEntry.objects.get(part_number="DEMO-LAMP-1")
        self.assertEqual(entry.times_confirmed, 1)
        self.assertEqual(entry.source, "parts_order")
        # Re-saving the same line must not inflate the count.
        self.client.post(url, data)
        entry.refresh_from_db()
        self.assertEqual(entry.times_confirmed, 1)

    def test_suggestions_match_make_model_year_and_area(self):
        match = PartsDatabaseEntry.objects.create(
            make="Ford", model="Focus", year_from=2018, year_to=2022,
            area="Front bumper", part_name="Bracket", part_number="DEMO-1",
            times_confirmed=3)
        PartsDatabaseEntry.objects.create(
            make="Ford", model="Fiesta", part_name="Bracket", part_number="DEMO-2")
        PartsDatabaseEntry.objects.create(
            make="Ford", model="Focus", year_from=2010, year_to=2014,
            part_name="Old bracket", part_number="DEMO-3")
        PartsDatabaseEntry.objects.create(
            make="Volkswagen", model="Golf", part_name="Bracket", part_number="DEMO-4")
        self.assertEqual(
            list(PartsDatabaseEntry.suggestions_for(self.vehicle)), [match])
        self.assertEqual(
            list(PartsDatabaseEntry.suggestions_for(self.vehicle, area="bumper")),
            [match])
        self.assertEqual(
            list(PartsDatabaseEntry.suggestions_for(self.vehicle, area="door")), [])
        self.client.force_login(self.user)
        detail = self.client.get(self.job.get_absolute_url())
        self.assertContains(detail, "From our parts database")
        self.assertContains(detail, "Confirmed 3×")
        self.assertContains(detail, "Confirm against the VIN")

    def test_add_suggestion_to_parts_order(self):
        entry = PartsDatabaseEntry.objects.create(
            make="Ford", model="Focus", part_name="Bracket", part_number="DEMO-1",
            supplier="Demo Parts", times_confirmed=2)
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("jobs:parts_database_add_to_job",
                    kwargs={"pk": self.job.pk, "entry_pk": entry.pk}))
        self.assertRedirects(response, self.job.get_absolute_url())
        line = PartsOrderLine.objects.get()
        self.assertEqual(line.part_number, "DEMO-1")
        self.assertEqual(line.status, "check_first")
        self.assertIn("Confirm against VIN", line.notes)
        entry.refresh_from_db()
        self.assertEqual(entry.times_used, 1)
        # The order line is already linked, so updating it does not recount.
        self.assertEqual(line.database_recorded_number, "DEMO-1")

    def test_database_search_and_manual_crud(self):
        PartsDatabaseEntry.objects.create(
            make="Ford", model="Focus", year_from=2018, year_to=2022,
            area="Front bumper", part_name="Bracket", part_number="DEMO-1")
        PartsDatabaseEntry.objects.create(
            make="Volkswagen", model="Golf", area="Door",
            part_name="Handle", part_number="DEMO-2")
        self.client.force_login(self.user)
        url = reverse("jobs:parts_database")
        self.assertContains(self.client.get(url), "DEMO-1")
        self.assertNotContains(self.client.get(url, {"make": "Volkswagen"}), "DEMO-1")
        self.assertContains(self.client.get(url, {"year": "2020"}), "DEMO-1")
        self.assertNotContains(self.client.get(url, {"year": "2015"}), "DEMO-1")
        self.assertContains(self.client.get(url, {"q": "handle"}), "DEMO-2")
        # Manual add, confirm again, edit, delete (with confirmation page).
        self.client.post(reverse("jobs:parts_database_add"), {
            "make": "Toyota", "model": "Yaris", "year_from": "", "year_to": "",
            "area": "Mirror", "side": "left", "part_name": "Mirror glass",
            "part_number": "DEMO-3", "supplier": "", "price": "",
            "source": "manual", "notes": ""})
        entry = PartsDatabaseEntry.objects.get(part_number="DEMO-3")
        self.assertEqual(entry.times_confirmed, 1)
        self.client.post(reverse("jobs:parts_database_confirm", kwargs={"pk": entry.pk}))
        entry.refresh_from_db()
        self.assertEqual(entry.times_confirmed, 2)
        self.client.post(reverse("jobs:parts_database_edit", kwargs={"pk": entry.pk}), {
            "make": "Toyota", "model": "Yaris", "year_from": "2020", "year_to": "2019",
            "area": "Mirror", "side": "left", "part_name": "Mirror glass",
            "part_number": "DEMO-3", "supplier": "", "price": "",
            "source": "manual", "notes": ""})
        entry.refresh_from_db()
        self.assertIsNone(entry.year_from)  # invalid year range rejected
        delete_url = reverse("jobs:parts_database_delete", kwargs={"pk": entry.pk})
        self.assertContains(self.client.get(delete_url), "Delete this part")
        self.assertTrue(PartsDatabaseEntry.objects.filter(pk=entry.pk).exists())
        self.client.post(delete_url)
        self.assertFalse(PartsDatabaseEntry.objects.filter(pk=entry.pk).exists())


from .models import PaintInfo as _PaintInfo
from .scan import job_qr_payload, parse_scan


class ScanParserTests(TestCase):
    def test_job_code_and_url(self):
        self.assertEqual(parse_scan("MJBODYSHOP:JOB:42")["job_id"], 42)
        self.assertEqual(parse_scan("MJBODYSHOP:JOB:42\nReg: AB12CDE")["kind"], "job")
        self.assertEqual(
            parse_scan("https://example.test/jobs/7/")["job_id"], 7)

    def test_vin_labelled_and_bare(self):
        vin = "WF0AXXWPMA1234567"
        self.assertEqual(len(vin), 17)
        self.assertEqual(parse_scan(f"VIN: {vin}")["vin"], vin)
        self.assertEqual(parse_scan(vin.lower())["vin"], vin.upper())
        self.assertEqual(parse_scan(vin)["kind"], "vin")

    def test_registration_formats(self):
        self.assertEqual(parse_scan("AB12 CDE")["registration"], "AB12CDE")
        self.assertEqual(parse_scan("Reg: XY99ZZZ")["registration"], "XY99ZZZ")

    def test_colour_and_part_labels(self):
        parsed = parse_scan("Colour code: FWHA\nPart no: 5K0-807-217")
        self.assertEqual(parsed["colour_code"], "FWHA")
        self.assertEqual(parsed["part_number"], "5K0-807-217")

    def test_bare_part_number_and_url(self):
        self.assertEqual(parse_scan("5K0-807-217")["kind"], "part")
        parsed = parse_scan("https://manufacturer.example/parts/abc")
        self.assertEqual(parsed["kind"], "url")
        self.assertTrue(parsed["url"].startswith("https://"))

    def test_door_shut_sticker_text(self):
        parsed = parse_scan(
            "VIN WF0AXXWPMA1234567\nPaint code: MOONDUST\nReg AB12CDE")
        self.assertEqual(parsed["vin"], "WF0AXXWPMA1234567")
        self.assertEqual(parsed["colour_code"], "MOONDUST")
        self.assertEqual(parsed["registration"], "AB12CDE")


class ScanViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("scanner", password="<redacted>")
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer, registration="AB12CDE", make="Ford",
            model="Focus", year=2019, vin="WF0AXXWPMA1234567")
        self.job = RepairJob.objects.create(
            customer=self.customer, vehicle=self.vehicle)

    def test_scan_and_label_login_required(self):
        for name, kwargs in [("jobs:scan", {}),
                             ("jobs:job_label", {"pk": self.job.pk})]:
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/login/", response.url)

    def test_job_label_and_detail_show_qr(self):
        self.client.force_login(self.user)
        label = self.client.get(reverse("jobs:job_label", kwargs={"pk": self.job.pk}))
        self.assertEqual(label.status_code, 200)
        self.assertContains(label, "<svg")
        self.assertContains(label, f"MJBODYSHOP:JOB:{self.job.pk}")
        self.assertContains(label, "AB12CDE")
        detail = self.client.get(self.job.get_absolute_url())
        self.assertContains(detail, "<svg")
        self.assertContains(
            detail, reverse("jobs:job_label", kwargs={"pk": self.job.pk}))
        self.assertIn(f"MJBODYSHOP:JOB:{self.job.pk}", job_qr_payload(self.job))

    def test_scan_job_code_matches_job(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("jobs:scan"), {"code": f"MJBODYSHOP:JOB:{self.job.pk}"})
        self.assertContains(response, "Open job")
        self.assertEqual([j.pk for j in response.context["matched_jobs"]],
                         [self.job.pk])

    def test_scan_vin_and_reg_match_job(self):
        self.client.force_login(self.user)
        for code in ["WF0AXXWPMA1234567", "AB12 CDE"]:
            response = self.client.post(reverse("jobs:scan"), {"code": code})
            self.assertEqual(
                [j.pk for j in response.context["matched_jobs"]],
                [self.job.pk], code)

    def test_scan_unknown_vehicle_offers_prefilled_create(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("jobs:scan"), {"code": "VIN: ZFA31200001234567"})
        self.assertContains(response, "Add vehicle with these details")
        self.assertContains(response, "vin=ZFA31200001234567")
        form = self.client.get(
            reverse("jobs:vehicle_create"),
            {"registration": "XY99ZZZ", "vin": "ZFA31200001234567",
             "colour_code": "FWHA"})
        self.assertContains(form, "XY99ZZZ")
        self.assertContains(form, "ZFA31200001234567")

    def test_scan_add_part_to_job_learns(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("jobs:scan"), {
            "code": "Part no: 5K0-807-217", "action": "add_part",
            "job_id": self.job.pk, "part_name": "Front bumper cover"})
        self.assertRedirects(response, self.job.get_absolute_url())
        line = PartsOrderLine.objects.get()
        self.assertEqual(line.part_number, "5K0-807-217")
        self.assertEqual(line.status, "check_first")
        entry = PartsDatabaseEntry.objects.get()
        self.assertEqual(entry.source, "part_itself")
        self.assertEqual(entry.make, "Ford")

    def test_scan_save_colour_code(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("jobs:scan"), {
            "code": "Colour code: FWHA", "action": "save_colour",
            "job_id": self.job.pk})
        self.assertRedirects(response, self.job.get_absolute_url())
        self.assertEqual(_PaintInfo.objects.get(job=self.job).colour_code, "FWHA")
        self.vehicle.refresh_from_db()
        self.assertEqual(self.vehicle.colour_code, "FWHA")

    def test_scan_nothing_saved_without_action(self):
        self.client.force_login(self.user)
        self.client.post(reverse("jobs:scan"), {"code": "Colour code: FWHA"})
        self.assertFalse(_PaintInfo.objects.filter(colour_code="FWHA").exists())


class WhistleTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("sam", password="test-pass-12345",
                                             first_name="Sam")
        self.other = User.objects.create_user("priya", password="test-pass-12345",
                                              first_name="Priya")
        self.customer = Customer.objects.create(name="Alex Example")
        self.vehicle = Vehicle.objects.create(
            customer=self.customer, registration="AB12CDE",
            make="Ford", model="Focus")
        self.job = RepairJob.objects.create(
            customer=self.customer, vehicle=self.vehicle,
            status=RepairJob.Status.PAINT)

    def test_stage_default_designated_minutes(self):
        self.assertEqual(self.job.designated_minutes, 90)  # paint default
        self.assertEqual(self.job.effective_designated_minutes, 90)
        self.assertEqual(self.job.stage_time_state, "ok")

    def test_whistle_raise_pop_note_and_badge_then_ack(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("jobs:whistle_raise", kwargs={"pk": self.job.pk}),
            {"reason": "paint_problem"})
        self.assertRedirects(response, self.job.get_absolute_url())
        self.job.refresh_from_db()
        self.assertTrue(self.job.whistle_active)
        self.assertEqual(self.job.whistle_by_name, "Sam")
        note = PopNote.objects.latest("created_at")
        self.assertIn("WHISTLE", note.title)
        self.assertIn("AB12CDE", note.title)
        self.assertIn("Paint problem", note.body)
        board = self.client.get(reverse("jobs:dashboard"))
        self.assertContains(board, "WHISTLE — Paint problem")
        self.assertContains(board, "I'm on it")
        # Someone else picks it up.
        self.client.force_login(self.other)
        self.client.post(reverse("jobs:whistle_ack", kwargs={"pk": self.job.pk}))
        self.job.refresh_from_db()
        self.assertFalse(self.job.whistle_active)
        self.assertEqual(self.job.whistle_ack_by_name, "Priya")
        self.assertIsNotNone(self.job.whistle_ack_at)
        self.assertIn("I'm on it", PopNote.objects.latest("created_at").title)

    def test_whistle_invalid_reason_and_login_required(self):
        response = self.client.post(
            reverse("jobs:whistle_raise", kwargs={"pk": self.job.pk}),
            {"reason": "need_hand"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)
        self.client.force_login(self.user)
        self.client.post(reverse("jobs:whistle_raise", kwargs={"pk": self.job.pk}),
                         {"reason": "bogus"})
        self.job.refresh_from_db()
        self.assertFalse(self.job.whistle_active)
        self.assertEqual(PopNote.objects.count(), 0)

    def test_timer_amber_then_over(self):
        RepairJob.objects.filter(pk=self.job.pk).update(
            stage_started_at=timezone.now() - timedelta(minutes=80))
        self.job.refresh_from_db()
        self.assertEqual(self.job.stage_time_state, "amber")  # 80/90 >= 80%
        RepairJob.objects.filter(pk=self.job.pk).update(
            stage_started_at=timezone.now() - timedelta(minutes=125))
        self.job.refresh_from_db()
        self.assertEqual(self.job.stage_time_state, "over")
        self.assertEqual(self.job.over_by_minutes, 35)
        self.assertIn("35 min over", self.job.stage_timer_label)

    def test_auto_whistle_fires_once_on_board(self):
        RepairJob.objects.filter(pk=self.job.pk).update(
            stage_started_at=timezone.now() - timedelta(minutes=125))
        self.client.force_login(self.user)
        board = self.client.get(reverse("jobs:dashboard"))
        self.assertContains(board, "35 min over")
        notes = PopNote.objects.filter(title__contains="mins over")
        self.assertEqual(notes.count(), 1)
        self.assertIn("AB12CDE is 35 mins over its Paint time", notes.get().title)
        # Refreshing never duplicates the auto-whistle.
        self.client.get(reverse("jobs:dashboard"))
        self.client.get(reverse("jobs:list"))
        self.client.get(reverse("jobs:detail", kwargs={"pk": self.job.pk}))
        self.assertEqual(PopNote.objects.filter(title__contains="mins over").count(), 1)

    def test_stage_change_resets_timer_and_default(self):
        RepairJob.objects.filter(pk=self.job.pk).update(
            stage_started_at=timezone.now() - timedelta(minutes=125),
            overrun_whistled_at=timezone.now())
        self.job.refresh_from_db()
        self.job.status = RepairJob.Status.QUALITY_CHECK
        self.job.save()
        self.job.refresh_from_db()
        self.assertEqual(self.job.designated_minutes, 60)  # QC default
        self.assertIsNone(self.job.overrun_whistled_at)
        self.assertLess(self.job.stage_elapsed_minutes, 2)
        self.assertEqual(self.job.stage_time_state, "ok")

    def test_custom_designated_minutes_and_timer_off(self):
        self.job.designated_minutes = 30
        self.job.status = RepairJob.Status.QUALITY_CHECK
        self.job.save()  # custom time typed in same edit is kept
        self.job.refresh_from_db()
        self.assertEqual(self.job.designated_minutes, 30)
        self.job.designated_minutes = 0
        self.job.save()
        self.assertIsNone(self.job.effective_designated_minutes)
        self.assertEqual(self.job.stage_time_state, "none")
