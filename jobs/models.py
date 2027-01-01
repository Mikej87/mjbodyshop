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

    class WhistleReason(models.TextChoices):
        NEED_HAND = "need_hand", "Need a hand"
        STUCK = "stuck", "Stuck"
        WAITING_PARTS = "waiting_parts", "Waiting on parts"
        PAINT_PROBLEM = "paint_problem", "Paint problem"
        OVER_TIME = "over_time", "Over time"

    # Sensible designated (allowed) minutes per stage. Editable per job;
    # moving stage resets the timer and, unless a custom time was typed in
    # the same edit, applies the new stage's default.
    STAGE_DESIGNATED_MINUTES = {
        Status.BOOKED_IN: 60,
        Status.AWAITING_APPROVAL: 240,
        Status.AWAITING_PARTS: 480,
        Status.IN_REPAIR: 240,
        Status.PAINT: 90,
        Status.QUALITY_CHECK: 60,
        Status.READY: 120,
        Status.COLLECTED: None,
    }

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
    # Whistle + designated stage time. The whistle is a one-tap "I need
    # help" flag on the job; it stays pulsing until someone taps
    # "I'm on it". The stage timer runs from stage_started_at against
    # designated_minutes; going over auto-whistles once per overrun.
    designated_minutes = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Designated (allowed) minutes for the current stage. "
                  "Blank uses the stage default; 0 turns the timer off.")
    stage_started_at = models.DateTimeField(default=timezone.now)
    whistle_reason = models.CharField(
        max_length=24, choices=WhistleReason.choices, blank=True)
    whistle_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="whistles_raised")
    whistle_by_name = models.CharField(max_length=120, blank=True)
    whistle_at = models.DateTimeField(null=True, blank=True)
    whistle_ack_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name="whistles_acknowledged")
    whistle_ack_by_name = models.CharField(max_length=120, blank=True)
    whistle_ack_at = models.DateTimeField(null=True, blank=True)
    overrun_whistled_at = models.DateTimeField(
        null=True, blank=True,
        help_text="When the automatic over-time whistle fired for the "
                  "current stage run (stops duplicate auto-whistles).")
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

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        if self.pk:
            old = RepairJob.objects.filter(pk=self.pk).only(
                "status", "designated_minutes").first()
            if old is not None:
                if old.status != self.status:
                    # New stage: restart the designated-time timer and
                    # clear any overrun whistle. Apply the new stage's
                    # default unless a custom time was typed in this edit.
                    self.stage_started_at = timezone.now()
                    self.overrun_whistled_at = None
                    if self.designated_minutes == old.designated_minutes:
                        self.designated_minutes = \
                            self.STAGE_DESIGNATED_MINUTES.get(self.status)
                    if update_fields is not None:
                        kwargs["update_fields"] = list(
                            dict.fromkeys([*update_fields, "stage_started_at",
                                           "overrun_whistled_at",
                                           "designated_minutes"]))
                elif old.designated_minutes != self.designated_minutes:
                    # A changed allowance is a fresh run: allow a new
                    # auto-whistle if it goes over the new time.
                    self.overrun_whistled_at = None
                    if update_fields is not None and \
                            "overrun_whistled_at" not in update_fields:
                        kwargs["update_fields"] = [
                            *update_fields, "overrun_whistled_at"]
        else:
            if self.designated_minutes is None:
                self.designated_minutes = \
                    self.STAGE_DESIGNATED_MINUTES.get(self.status)
            if not self.stage_started_at:
                self.stage_started_at = timezone.now()
        super().save(*args, **kwargs)

    # --- Whistle / designated stage time ---------------------------------
    @property
    def whistle_active(self):
        return bool(self.whistle_reason and not self.whistle_ack_at)

    @property
    def effective_designated_minutes(self):
        """Designated minutes in force; None means no timer for this stage."""
        if not self.is_open:
            return None
        if self.designated_minutes is not None:
            return self.designated_minutes or None
        return self.STAGE_DESIGNATED_MINUTES.get(self.status)

    @property
    def stage_elapsed_minutes(self):
        if not self.stage_started_at:
            return 0
        return max(0, int((timezone.now() - self.stage_started_at)
                          .total_seconds() // 60))

    @property
    def stage_time_state(self):
        """ok (green) / amber (>=80%) / over (red) / none (no timer)."""
        designated = self.effective_designated_minutes
        if not designated:
            return "none"
        elapsed = self.stage_elapsed_minutes
        if elapsed > designated:
            return "over"
        if elapsed >= designated * 0.8:
            return "amber"
        return "ok"

    @property
    def is_over_designated_time(self):
        return self.stage_time_state == "over"

    @property
    def over_by_minutes(self):
        designated = self.effective_designated_minutes
        if not designated:
            return 0
        return max(0, self.stage_elapsed_minutes - designated)

    @property
    def stage_timer_label(self):
        designated = self.effective_designated_minutes
        if not designated:
            return ""
        elapsed = self.stage_elapsed_minutes
        if elapsed > designated:
            return (f"{elapsed} min in stage · {elapsed - designated} min "
                    f"over the {designated} min designated time")
        return (f"{elapsed} of {designated} min in stage · "
                f"{designated - elapsed} min left")

    def raise_whistle(self, user, reason):
        now = timezone.now()
        self.whistle_reason = reason
        self.whistle_by = user if user and user.is_authenticated else None
        self.whistle_by_name = (
            user.get_full_name() or user.username
            if user and user.is_authenticated else "")
        self.whistle_at = now
        self.whistle_ack_by = None
        self.whistle_ack_by_name = ""
        self.whistle_ack_at = None
        self.save(update_fields=[
            "whistle_reason", "whistle_by", "whistle_by_name", "whistle_at",
            "whistle_ack_by", "whistle_ack_by_name", "whistle_ack_at",
            "updated_at"])

    def acknowledge_whistle(self, user):
        self.whistle_ack_by = user if user and user.is_authenticated else None
        self.whistle_ack_by_name = (
            user.get_full_name() or user.username
            if user and user.is_authenticated else "")
        self.whistle_ack_at = timezone.now()
        self.save(update_fields=[
            "whistle_ack_by", "whistle_ack_by_name", "whistle_ack_at",
            "updated_at"])

    def claim_overrun_whistle(self):
        """Atomically claim the one auto-whistle for this overrun.

        Returns True only for the caller that wins, so refreshing the
        board never sends duplicate over-time pop notes.
        """
        if not self.is_over_designated_time or self.overrun_whistled_at:
            return False
        claimed = RepairJob.objects.filter(
            pk=self.pk, overrun_whistled_at__isnull=True).update(
            overrun_whistled_at=timezone.now())
        if claimed:
            self.overrun_whistled_at = timezone.now()
        return bool(claimed)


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
    # Parts-database learning: which entry this line taught/confirmed, and the
    # exact number recorded, so re-saving the line does not inflate counts.
    database_entry = models.ForeignKey(
        "PartsDatabaseEntry", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="order_lines")
    database_recorded_number = models.CharField(max_length=80, blank=True)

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


class PartsDatabaseEntry(models.Model):
    """MJBodyshop's own parts knowledge base.

    Learned from parts staff have actually confirmed (supplier invoice, the
    part itself, a public catalogue, manual entry) — never scraped or copied
    from a licensed catalogue such as PartsLink24. Every confirmed part
    number saved on a job upserts an entry here, so the database grows with
    every job and the next similar car gets a suggestion with its track
    record (times confirmed, source) so staff can judge how much to trust
    it. Always confirm against the VIN before ordering.
    """

    class Source(models.TextChoices):
        SUPPLIER_INVOICE = "supplier_invoice", "Supplier invoice"
        PART_ITSELF = "part_itself", "The part itself"
        PUBLIC_CATALOGUE = "public_catalogue", "Public catalogue"
        PARTS_ORDER = "parts_order", "Parts order"
        MANUAL = "manual", "Manual entry"
        DEMO = "demo", "Demo data"

    class Side(models.TextChoices):
        LEFT = "left", "Left / nearside"
        RIGHT = "right", "Right / offside"
        BOTH = "both", "Both sides"
        CENTRE = "centre", "Centre"

    make = models.CharField(max_length=80, blank=True)
    model = models.CharField(max_length=80, blank=True)
    year_from = models.PositiveSmallIntegerField(null=True, blank=True)
    year_to = models.PositiveSmallIntegerField(null=True, blank=True)
    area = models.CharField(max_length=80, blank=True,
                            help_text="e.g. Front bumper, Door, Rear quarter")
    side = models.CharField(max_length=16, choices=Side.choices, blank=True)
    part_name = models.CharField(max_length=200)
    part_number = models.CharField("OEM part number", max_length=80)
    supplier = models.CharField(max_length=120, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=24, choices=Source.choices, default=Source.MANUAL)
    notes = models.TextField(blank=True)
    times_confirmed = models.PositiveIntegerField(default=1)
    times_used = models.PositiveIntegerField(default=0)
    last_confirmed_at = models.DateTimeField(null=True, blank=True)
    last_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="confirmed_parts")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["make", "model", "-times_confirmed", "part_name"]
        verbose_name = "Parts database entry"
        verbose_name_plural = "Parts database entries"
        constraints = [
            models.UniqueConstraint(
                fields=["make", "model", "part_number"],
                name="unique_part_per_make_model"),
        ]

    def __str__(self):
        vehicle = " ".join(p for p in [self.make, self.model] if p)
        return f"{self.part_name} {self.part_number} ({vehicle})".strip()

    def clean(self):
        if self.year_from and self.year_to and self.year_to < self.year_from:
            raise ValidationError({"year_to": "Year to cannot be before year from."})

    def save(self, *args, **kwargs):
        self.make = self.make.strip()
        self.model = self.model.strip()
        self.part_number = self.part_number.strip()
        super().save(*args, **kwargs)

    @property
    def year_range(self):
        if self.year_from and self.year_to:
            return str(self.year_from) if self.year_from == self.year_to \
                else f"{self.year_from}–{self.year_to}"
        if self.year_from:
            return f"{self.year_from} onwards"
        if self.year_to:
            return f"up to {self.year_to}"
        return "year not recorded"

    @classmethod
    def record_confirmed(cls, *, vehicle=None, make="", model="", year=None,
                         area="", side="", part_name="", part_number="",
                         supplier="", price=None, source=None, notes="",
                         user=None):
        """Learn from a confirmed part: upsert by make/model/part number.

        Returns the entry, or None when there is no part number to learn.
        Re-confirming an existing entry increments its count, widens the
        year range to cover this car, and refreshes supplier/price/notes
        when new values are given.
        """
        part_number = (part_number or "").strip()
        if not part_number:
            return None
        if vehicle is not None:
            make = make or vehicle.make
            model = model or vehicle.model
            year = year or vehicle.year
        make, model = (make or "").strip(), (model or "").strip()
        entry = (cls.objects.filter(make__iexact=make, model__iexact=model,
                                    part_number__iexact=part_number).first())
        now = timezone.now()
        if entry is None:
            return cls.objects.create(
                make=make, model=model,
                year_from=year, year_to=year,
                area=(area or "").strip(), side=side or "",
                part_name=(part_name or "").strip() or part_number,
                part_number=part_number, supplier=(supplier or "").strip(),
                price=price, source=source or cls.Source.MANUAL,
                notes=(notes or "").strip(), times_confirmed=1,
                last_confirmed_at=now,
                last_confirmed_by=user if user and user.is_authenticated else None)
        entry.times_confirmed = models.F("times_confirmed") + 1
        if year:
            entry.year_from = min(entry.year_from, year) if entry.year_from else year
            entry.year_to = max(entry.year_to, year) if entry.year_to else year
        if part_name and part_name.strip():
            entry.part_name = part_name.strip()
        if area and area.strip() and not entry.area:
            entry.area = area.strip()
        if side and not entry.side:
            entry.side = side
        if supplier and supplier.strip():
            entry.supplier = supplier.strip()
        if price is not None:
            entry.price = price
        if source:
            entry.source = source
        if notes and notes.strip() and notes.strip() not in entry.notes:
            entry.notes = (entry.notes + "\n" + notes.strip()).strip()
        entry.last_confirmed_at = now
        if user and user.is_authenticated:
            entry.last_confirmed_by = user
        entry.save()
        entry.refresh_from_db()
        return entry

    @classmethod
    def suggestions_for(cls, vehicle, area=""):
        """Entries matching a vehicle's make/model/year (and area if given)."""
        if vehicle is None or not (vehicle.make or vehicle.model):
            return cls.objects.none()
        qs = cls.objects.all()
        if vehicle.make:
            qs = qs.filter(make__iexact=vehicle.make.strip())
        if vehicle.model:
            qs = qs.filter(models.Q(model__iexact=vehicle.model.strip())
                           | models.Q(model=""))
        if vehicle.year:
            qs = qs.filter(
                models.Q(year_from__isnull=True) | models.Q(year_from__lte=vehicle.year),
                models.Q(year_to__isnull=True) | models.Q(year_to__gte=vehicle.year))
        if area:
            qs = qs.filter(area__icontains=area.strip())
        return qs.order_by("-times_confirmed", "-times_used", "part_name")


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
