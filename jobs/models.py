from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Customer(models.Model):
    name = models.CharField(max_length=160)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    customer = models.ForeignKey(
        Customer, on_delete=models.CASCADE, related_name="vehicles"
    )
    registration = models.CharField(max_length=16, unique=True)
    vin = models.CharField("VIN", max_length=32, blank=True)
    make = models.CharField(max_length=80, blank=True)
    model = models.CharField(max_length=80, blank=True)
    trim = models.CharField(max_length=80, blank=True)
    colour = models.CharField(max_length=50, blank=True)
    colour_code = models.CharField(max_length=40, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["registration"]

    def save(self, *args, **kwargs):
        self.registration = self.registration.strip().upper().replace(" ", "")
        super().save(*args, **kwargs)

    def __str__(self):
        description = " ".join(
            part for part in [self.make, self.model] if part
        )
        return f"{self.registration} {description}".strip()


class Technician(models.Model):
    """Employee profile; optionally linked to a login user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="technician_profile",
    )
    name = models.CharField(max_length=120)
    department = models.CharField(
        max_length=32,
        blank=True,
        choices=[
            ("panel", "Panel"),
            ("paint", "Paint"),
            ("parts", "Parts"),
            ("reception", "Reception"),
            ("manager", "Manager"),
            ("other", "Other"),
        ],
    )
    role = models.CharField(
        max_length=80,
        blank=True,
        help_text="For example: panel, paint, MET, estimator.",
    )
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class RepairJob(models.Model):
    class Status(models.TextChoices):
        BOOKED_IN = "booked_in", "Booked in"
        AWAITING_APPROVAL = "awaiting_approval", "Awaiting approval"
        AWAITING_PARTS = "awaiting_parts", "Awaiting parts"
        IN_REPAIR = "in_repair", "In repair"
        PAINT = "paint", "Paint"
        QUALITY_CHECK = "quality_check", "Quality check"
        READY = "ready", "Ready to collect"
        COLLECTED = "collected", "Collected"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"
        URGENT = "urgent", "Urgent"

    OPEN_STATUSES = [
        Status.BOOKED_IN,
        Status.AWAITING_APPROVAL,
        Status.AWAITING_PARTS,
        Status.IN_REPAIR,
        Status.PAINT,
        Status.QUALITY_CHECK,
        Status.READY,
    ]

    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="repair_jobs"
    )
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.PROTECT, related_name="repair_jobs"
    )
    technician = models.ForeignKey(
        Technician,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="repair_jobs",
    )
    status = models.CharField(
        max_length=32, choices=Status.choices, default=Status.BOOKED_IN
    )
    priority = models.CharField(
        max_length=16, choices=Priority.choices, default=Priority.NORMAL
    )
    booked_in_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True)
    insurer = models.CharField(max_length=120, blank=True)
    claim_reference = models.CharField(max_length=80, blank=True)
    damage_description = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date", "-priority", "-created_at"]

    def __str__(self):
        return f"Job {self.pk}: {self.vehicle.registration} ({self.get_status_display()})"

    def get_absolute_url(self):
        return reverse("jobs:detail", kwargs={"pk": self.pk})

    @property
    def is_open(self):
        return self.status in self.OPEN_STATUSES

    @property
    def is_overdue(self):
        return bool(
            self.is_open
            and self.due_date
            and self.due_date < timezone.localdate()
        )

    @property
    def is_due_today(self):
        return bool(
            self.is_open and self.due_date == timezone.localdate()
        )


DEPARTMENTS = [
    ("all", "Everyone"),
    ("panel", "Panel"),
    ("paint", "Paint"),
    ("parts", "Parts"),
    ("reception", "Reception"),
    ("manager", "Manager"),
]


class DamageAssessment(models.Model):
    class Severity(models.TextChoices):
        LIGHT = "light", "Light"
        MODERATE = "moderate", "Moderate"
        HEAVY = "heavy", "Heavy"
        SEVERE = "severe", "Severe"

    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, related_name="damage_assessments")
    area = models.CharField(max_length=32)
    area_label = models.CharField(max_length=80, blank=True)
    severity = models.CharField(max_length=16, choices=Severity.choices, default=Severity.MODERATE)
    visible_damage = models.JSONField(default=list, blank=True)
    warnings = models.JSONField(default=list, blank=True)
    next_steps = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.area_label or self.area} ({self.get_severity_display()}) — job {self.job_id}"


class PredictedPart(models.Model):
    class Level(models.TextChoices):
        LIKELY = "likely", "Likely needed"
        POSSIBLE = "possible", "Possible — order/inspect"
        CHECK = "check", "Check on strip"

    assessment = models.ForeignKey(DamageAssessment, on_delete=models.CASCADE, related_name="predicted_parts")
    part_name = models.CharField(max_length=200)
    level = models.CharField(max_length=16, choices=Level.choices)
    reason = models.TextField(blank=True)
    ticked_off = models.BooleanField(default=False, help_text="Confirmed/checked during strip-down.")
    ticked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    ticked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["level", "part_name"]

    def __str__(self):
        return f"{self.part_name} ({self.get_level_display()})"


class PartsOrder(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New — to order"
        ORDERED = "ordered", "Ordered"
        PART_RECEIVED = "part_received", "Part received"
        ALL_RECEIVED = "all_received", "All received"

    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, related_name="parts_orders")
    source = models.CharField(max_length=160, blank=True, help_text="e.g. Damage checker, Parts catalogue, Manual")
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.NEW)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Parts order #{self.pk} — job {self.job_id} ({self.get_status_display()})"


class PartsOrderLine(models.Model):
    class Status(models.TextChoices):
        TO_ORDER = "to_order", "To order"
        CHECK_FIRST = "check_first", "Check first"
        ORDERED = "ordered", "Ordered"
        RECEIVED = "received", "Received"

    order = models.ForeignKey(PartsOrder, on_delete=models.CASCADE, related_name="lines")
    part_name = models.CharField(max_length=200)
    part_number = models.CharField(max_length=80, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=120, blank=True)
    eta = models.DateField("ETA", null=True, blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.TO_ORDER)
    diagram_ref = models.CharField(max_length=120, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.part_name


class CataloguePart(models.Model):
    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, related_name="catalogue_parts")
    area = models.CharField(max_length=80, blank=True)
    part_name = models.CharField(max_length=200)
    part_number = models.CharField(max_length=80, blank=True)
    quantity = models.PositiveSmallIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    supplier = models.CharField(max_length=120, blank=True)
    diagram_ref = models.CharField(max_length=120, blank=True)
    diagram_url = models.URLField(blank=True)
    diagram_image = models.ImageField(upload_to="diagram-photos/%Y/%m/", blank=True, null=True)
    notes = models.TextField(blank=True)
    sent_to_parts = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.part_name} {self.part_number}".strip()


class PaintInfo(models.Model):
    class SprayOut(models.TextChoices):
        NOT_DONE = "not_done", "Not done"
        DONE_MATCH = "done_match", "Done — match confirmed"
        DONE_ADJUST = "done_adjust", "Done — adjustment needed"

    job = models.OneToOneField(RepairJob, on_delete=models.CASCADE, related_name="paint_info")
    colour_code = models.CharField(max_length=40, blank=True)
    colour_name = models.CharField(max_length=80, blank=True)
    finish = models.CharField(max_length=40, blank=True, help_text="e.g. solid, metallic, pearl, tri-coat")
    sikkens_variant = models.CharField("Sikkens Autowave 2.0 variant", max_length=120, blank=True)
    mixit_formula = models.CharField("MIXIT formula name/code", max_length=160, blank=True)
    mixit_variant = models.CharField("Variant chosen in MIXIT", max_length=120, blank=True)
    mixit_checked_date = models.DateField(null=True, blank=True)
    mixit_checked_by = models.CharField(max_length=120, blank=True)
    spray_out_status = models.CharField(max_length=24, choices=SprayOut.choices, default=SprayOut.NOT_DONE)
    blend_panels = models.CharField(max_length=200, blank=True)
    painter_notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Paint — job {self.job_id} {self.colour_code}".strip()


class JobPhoto(models.Model):
    class Stage(models.TextChoices):
        ARRIVAL = "arrival", "Arrival / before"
        STRIP = "strip", "Strip-down"
        REPAIR = "repair", "Repair in progress"
        PAINT = "paint", "Paint"
        QC = "qc", "Quality check"
        COMPLETE = "complete", "Complete / after"
        OTHER = "other", "Other"

    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="job-photos/%Y/%m/")
    stage = models.CharField(max_length=24, choices=Stage.choices, default=Stage.ARRIVAL)
    caption = models.CharField(max_length=200, blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_by_name = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Photo job {self.job_id} ({self.get_stage_display()})"


class SignOff(models.Model):
    """Locked completion sign-off; a new one supersedes, history is kept."""

    CHECKLIST_FIELDS = [
        "repair_to_standard", "paint_finish", "panel_gaps", "lights_sensors_adas",
        "road_test", "valet", "parts_fitted",
    ]

    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, related_name="signoffs")
    technician = models.ForeignKey(Technician, on_delete=models.SET_NULL, null=True, blank=True)
    technician_name = models.CharField(max_length=120)
    repair_to_standard = models.CharField(max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="done")
    paint_finish = models.CharField("Paint finish / colour match", max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="done")
    panel_gaps = models.CharField("Panel gaps / alignment", max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="done")
    lights_sensors_adas = models.CharField("Lights / sensors / ADAS recalibration", max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="na")
    road_test = models.CharField(max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="na")
    valet = models.CharField(max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="done")
    parts_fitted = models.CharField("Parts fitted as ordered", max_length=8, choices=[("done", "Done"), ("na", "N/A")], default="done")
    notes = models.TextField(blank=True, help_text="Notes / defects")
    signature = models.TextField(help_text="Signature image as a data URL drawn on screen.")
    customer_name = models.CharField(max_length=120, blank=True)
    customer_signature = models.TextField(blank=True)
    supersede_reason = models.CharField(max_length=200, blank=True)
    is_current = models.BooleanField(default=True)
    signed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    signed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-signed_at"]

    def __str__(self):
        return f"Sign-off job {self.job_id} by {self.technician_name}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Sign-offs are locked. Create a new sign-off with a supersede reason instead.")
        super().save(*args, **kwargs)


class PopNote(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True)
    department = models.CharField(max_length=24, choices=DEPARTMENTS, default="all")
    job = models.ForeignKey(RepairJob, on_delete=models.CASCADE, null=True, blank=True, related_name="pop_notes")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_by_name = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    seen_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="seen_pop_notes")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
