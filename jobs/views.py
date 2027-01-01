from urllib.parse import quote_plus

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, TemplateView, UpdateView

from .damage import predict
from .scan import job_qr_payload, parse_scan
from .forms import (
    CataloguePartForm, CustomerForm, DamageForm, JobPhotoForm, PaintInfoForm,
    PartsDatabaseEntryForm, PartsLineForm, PopNoteForm, RepairJobForm, SignOffForm,
    TechnicianForm, VehicleForm,
)
from .models import (
    CataloguePart, Customer, DamageAssessment, JobPhoto, PaintInfo, PopNote,
    PartsDatabaseEntry, PartsOrder, PartsOrderLine, PredictedPart, RepairJob,
    SignOff, Technician, Vehicle,
)


def job_queryset():
    return RepairJob.objects.select_related("customer", "vehicle", "technician")


def job_qr_svg(job, scale=5):
    """Inline SVG QR label code for a job (segno: pure Python, no deps)."""
    import segno

    return segno.make(job_qr_payload(job), error="m").svg_inline(scale=scale)


def notify(user, title, body="", job=None, department="all"):
    note = PopNote.objects.create(
        title=title, body=body, job=job, department=department,
        created_by=user if user.is_authenticated else None,
        created_by_name=user.get_full_name() or user.username if user.is_authenticated else "",
    )
    if user.is_authenticated:
        note.seen_by.add(user)
    return note


def check_overrun_whistles(user=None):
    """Auto-whistle jobs that have gone over their designated stage time.

    Runs when staff open the board/list/detail (pop notes are in-app only,
    there are no push notifications). claim_overrun_whistle() guarantees
    one pop note per overrun, however often pages are refreshed.
    """
    fired = []
    candidates = job_queryset().filter(
        status__in=RepairJob.OPEN_STATUSES, overrun_whistled_at__isnull=True)
    for job in candidates:
        if job.claim_overrun_whistle():
            notify(
                user,
                f"⏰ WHISTLE — {job.vehicle.registration} is "
                f"{job.over_by_minutes} mins over its "
                f"{job.get_status_display()} time",
                f"{job.vehicle.registration} ({job.customer.name}) has been "
                f"in {job.get_status_display()} for "
                f"{job.stage_elapsed_minutes} mins; designated time is "
                f"{job.effective_designated_minutes} mins"
                + (f". Technician: {job.technician.name}."
                   if job.technician else "."),
                job=job, department="manager")
            fired.append(job)
    return fired


def _safe_next(request, job):
    nxt = request.POST.get("next", "")
    return nxt if nxt.startswith("/") and not nxt.startswith("//") \
        else job.get_absolute_url()


@login_required
@require_POST
def whistle_raise(request, pk):
    """One-tap whistle: I need help on this job."""
    job = get_object_or_404(job_queryset(), pk=pk)
    reason = request.POST.get("reason", "")
    if reason not in RepairJob.WhistleReason.values:
        messages.error(request, "Pick a whistle reason.")
        return redirect(_safe_next(request, job))
    job.raise_whistle(request.user, reason)
    who = request.user.get_full_name() or request.user.username
    notify(request.user,
           f"🟡 WHISTLE — {who} needs help on {job.vehicle.registration}",
           f"{job.get_whistle_reason_display()} · {job.get_status_display()} "
           f"· {job.customer.name} · "
           f"{timezone.localtime(job.whistle_at):%H:%M}. "
           f"Tap “I'm on it” on the job when you pick this up.",
           job=job, department="all")
    messages.success(request, "Whistle blown — pop note sent to everyone.")
    return redirect(_safe_next(request, job))


@login_required
@require_POST
def whistle_ack(request, pk):
    """“I'm on it”: acknowledge and clear the pulsing whistle badge."""
    job = get_object_or_404(job_queryset(), pk=pk)
    if job.whistle_active:
        reason = job.get_whistle_reason_display()
        job.acknowledge_whistle(request.user)
        who = request.user.get_full_name() or request.user.username
        notify(request.user,
               f"✅ I'm on it — {job.vehicle.registration}",
               f"{who} picked up the whistle ({reason}) raised by "
               f"{job.whistle_by_name or 'staff'}.",
               job=job, department="all")
        messages.success(request, "Whistle acknowledged — you're on it.")
    return redirect(_safe_next(request, job))


def create_parts_order(user, job, lines, source):
    """lines: dicts with part_name and optional number/qty/price/status/diagram_ref/notes."""
    order = PartsOrder.objects.create(job=job, source=source, created_by=user)
    for line in lines:
        line = dict(line)
        entry = line.pop("database_entry", None)
        created = PartsOrderLine.objects.create(order=order, **line)
        if entry is not None:
            created.database_entry = entry
            created.database_recorded_number = created.part_number
            created.save(update_fields=["database_entry", "database_recorded_number"])
    notify(user, f"Parts order for {job.vehicle.registration}",
           f"{len(lines)} part(s) sent to the Parts Department ({source}).",
           job=job, department="parts")
    return order


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "jobs/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        check_overrun_whistles(self.request.user)
        today = timezone.localdate()
        jobs = job_queryset().annotate(photo_count=Count("photos", distinct=True))
        counts = {r["status"]: r["total"] for r in jobs.values("status").annotate(total=Count("id"))}
        context["columns"] = [
            {"value": v, "label": label, "count": counts.get(v, 0),
             "jobs": jobs.filter(status=v)[:12]}
            for v, label in RepairJob.Status.choices if v != RepairJob.Status.COLLECTED
        ]
        context["overdue_jobs"] = jobs.filter(status__in=RepairJob.OPEN_STATUSES, due_date__lt=today)
        context["due_today_jobs"] = jobs.filter(status__in=RepairJob.OPEN_STATUSES, due_date=today)
        context["open_count"] = jobs.filter(status__in=RepairJob.OPEN_STATUSES).count()
        context["whistle_jobs"] = [
            j for j in jobs.filter(status__in=RepairJob.OPEN_STATUSES)
            if j.whistle_active or j.is_over_designated_time]
        return context


class JobListView(LoginRequiredMixin, ListView):
    model = RepairJob
    template_name = "jobs/job_list.html"
    context_object_name = "jobs"
    paginate_by = 50

    def get_queryset(self):
        check_overrun_whistles(self.request.user)
        qs = job_queryset()
        status, query = self.request.GET.get("status", ""), self.request.GET.get("q", "").strip()
        if status in RepairJob.Status.values:
            qs = qs.filter(status=status)
        if query:
            qs = qs.filter(
                Q(customer__name__icontains=query)
                | Q(vehicle__registration__icontains=query.replace(" ", ""))
                | Q(vehicle__vin__icontains=query) | Q(vehicle__make__icontains=query)
                | Q(vehicle__model__icontains=query) | Q(claim_reference__icontains=query)
                | Q(insurer__icontains=query))
        return qs

    def get_context_data(self, **kwargs):
        c = super().get_context_data(**kwargs)
        c.update(statuses=RepairJob.Status.choices,
                 selected_status=self.request.GET.get("status", ""),
                 query=self.request.GET.get("q", ""))
        return c


def catalogue_links(job):
    v = job.vehicle
    terms = " ".join(x for x in [v.make, v.model, str(v.year or "")] if x).strip()
    links = [
        ("7zap parts catalogue", "https://7zap.com/en/"),
        ("Partsouq", "https://partsouq.com/"),
        ("Catcar", "https://www.catcar.info/en/"),
        ("PartsLink24 (trade login)", "https://www.partslink24.com/"),
        ("Autodoc cross-check", "https://www.autodoc.co.uk/"),
        ("Diagram search", f"https://www.google.com/search?q={quote_plus(terms + ' parts diagram exploded view')}"),
    ]
    make = (v.make or "").lower()
    if make in ("bmw", "mini"):
        links.insert(0, ("RealOEM (BMW/Mini)", "https://www.realoem.com/bmw/enUS/select"))
    if make in ("volkswagen", "vw", "audi", "skoda", "seat", "cupra"):
        links.insert(0, ("ETKA diagram search (VW Group)",
                         f"https://www.google.com/search?q={quote_plus('ETKA ' + terms + ' parts diagram')}"))
    return links


class JobDetailView(LoginRequiredMixin, DetailView):
    model = RepairJob
    template_name = "jobs/job_detail.html"
    context_object_name = "job"

    def get_queryset(self):
        return job_queryset().prefetch_related(
            "damage_assessments__predicted_parts", "parts_orders__lines",
            "catalogue_parts", "photos", "signoffs", "pop_notes")

    def get_context_data(self, **kwargs):
        c = super().get_context_data(**kwargs)
        check_overrun_whistles(self.request.user)
        job = self.object
        job.refresh_from_db()
        paint, _ = PaintInfo.objects.get_or_create(
            job=job, defaults={"colour_code": job.vehicle.colour_code,
                               "colour_name": job.vehicle.colour})
        c.update(paint=paint, catalogue_links=catalogue_links(job),
                 parts_suggestions=PartsDatabaseEntry.suggestions_for(job.vehicle)[:10],
                 current_signoff=job.signoffs.filter(is_current=True).first(),
                 job_qr_svg=job_qr_svg(job), job_qr_payload=job_qr_payload(job))
        return c


class JobCreateView(LoginRequiredMixin, CreateView):
    model = RepairJob
    form_class = RepairJobForm
    template_name = "jobs/job_form.html"

    def get_context_data(self, **kwargs):
        c = super().get_context_data(**kwargs); c["title"] = "Add repair job"; return c

    def get_initial(self):
        initial = super().get_initial()
        for field in ("customer", "vehicle"):
            value = self.request.GET.get(field, "")
            if value.isdigit():
                initial[field] = int(value)
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        notify(self.request.user, f"New job {self.object.vehicle.registration}",
               f"{self.object.customer.name} — {self.object.get_status_display()}", job=self.object)
        return response


class JobUpdateView(LoginRequiredMixin, UpdateView):
    model = RepairJob
    form_class = RepairJobForm
    template_name = "jobs/job_form.html"

    def get_context_data(self, **kwargs):
        c = super().get_context_data(**kwargs); c["title"] = f"Edit job {self.object.pk}"; return c

    def form_valid(self, form):
        old_status = RepairJob.objects.get(pk=self.object.pk).status
        response = super().form_valid(form)
        if old_status != self.object.status:
            notify(self.request.user, f"{self.object.vehicle.registration} moved stage",
                   f"Now: {self.object.get_status_display()}", job=self.object)
        return response


def _simple_create(model, form_class, title):
    class View(LoginRequiredMixin, CreateView):
        template_name = "jobs/simple_form.html"
        success_url = reverse_lazy("jobs:create")

        def get_context_data(self, **kwargs):
            c = super().get_context_data(**kwargs); c["title"] = title; return c

        def get_initial(self):
            # Prefill from a scan (e.g. /vehicles/new/?registration=..&vin=..).
            initial = super().get_initial()
            fields = {f.name for f in model._meta.fields}
            for key, value in self.request.GET.items():
                if key in fields and value:
                    initial[key] = int(value) if value.isdigit() and key.endswith("_id") else value
            return initial
    View.model, View.form_class = model, form_class
    return View


CustomerCreateView = _simple_create(Customer, CustomerForm, "Add customer")
VehicleCreateView = _simple_create(Vehicle, VehicleForm, "Add vehicle")
TechnicianCreateView = _simple_create(Technician, TechnicianForm, "Add technician")


@login_required
def damage_checker(request, pk):
    job = get_object_or_404(job_queryset(), pk=pk)
    result = None
    if request.method == "POST":
        form = DamageForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            result = predict(data["area"], data["severity"], data["visible_damage"])
            if request.POST.get("action") == "save":
                assessment = DamageAssessment.objects.create(
                    job=job, area=data["area"], area_label=result["area_label"],
                    severity=data["severity"], visible_damage=data["visible_damage"],
                    warnings=result["warnings"], next_steps=result["next_steps"],
                    created_by=request.user)
                for p in result["parts"]:
                    PredictedPart.objects.create(
                        assessment=assessment, part_name=p["part"],
                        level=p["level"], reason=p["why"])
                notify(request.user, f"Damage prediction saved — {job.vehicle.registration}",
                       f"{result['area_label']} ({data['severity']}), {len(result['parts'])} predicted part(s).",
                       job=job)
                if data["auto_order"]:
                    lines = [{"part_name": p["part"], "notes": p["why"],
                              "status": "to_order" if p["level"] == "likely" else "check_first"}
                             for p in result["parts"] if p["level"] in ("likely", "possible")]
                    if lines:
                        create_parts_order(request.user, job, lines,
                                           f"Damage checker ({result['area_label']}, {data['severity']})")
                        if job.status == RepairJob.Status.BOOKED_IN:
                            job.status = RepairJob.Status.AWAITING_PARTS
                            job.save(update_fields=["status"])
                messages.success(request, "Prediction saved to the job.")
                return redirect(job.get_absolute_url())
    else:
        form = DamageForm(initial={"severity": "moderate"})
    return render(request, "jobs/damage.html", {"job": job, "form": form, "result": result})


@login_required
@require_POST
def tick_predicted_part(request, pk):
    part = get_object_or_404(PredictedPart, pk=pk)
    part.ticked_off = not part.ticked_off
    part.ticked_by = request.user if part.ticked_off else None
    part.ticked_at = timezone.now() if part.ticked_off else None
    part.save()
    return redirect(part.assessment.job.get_absolute_url())


@login_required
def catalogue_add(request, pk):
    job = get_object_or_404(job_queryset(), pk=pk)
    if request.method == "POST":
        form = CataloguePartForm(request.POST, request.FILES)
        if form.is_valid():
            part = form.save(commit=False)
            part.job, part.created_by = job, request.user
            part.save()
            entry = None
            if form.cleaned_data["save_to_database"] and part.part_number:
                entry = PartsDatabaseEntry.record_confirmed(
                    vehicle=job.vehicle, area=part.area,
                    part_name=part.part_name, part_number=part.part_number,
                    supplier=part.supplier, price=part.price,
                    source=form.cleaned_data["database_source"] or None,
                    notes=part.notes, user=request.user)
            if form.cleaned_data["send_to_parts"]:
                create_parts_order(request.user, job, [{
                    "part_name": part.part_name, "part_number": part.part_number,
                    "quantity": part.quantity, "price": part.price, "supplier": part.supplier,
                    "diagram_ref": part.diagram_ref, "notes": part.notes,
                    "database_entry": entry}],
                    "Parts catalogue")
                part.sent_to_parts = True
                part.save(update_fields=["sent_to_parts"])
            if entry is not None:
                messages.success(
                    request,
                    f"Exact part saved — and learned into our parts database "
                    f"(confirmed {entry.times_confirmed}× for "
                    f"{entry.make} {entry.model}).".strip())
            else:
                messages.success(request, "Exact part saved.")
            return redirect(job.get_absolute_url())
    else:
        form = CataloguePartForm(initial={"area": request.GET.get("area", "")})
    area = request.GET.get("area", "").strip()
    return render(request, "jobs/catalogue.html", {
        "job": job, "form": form, "links": catalogue_links(job), "area": area,
        "parts_suggestions": PartsDatabaseEntry.suggestions_for(job.vehicle, area=area)[:10],
    })


@login_required
def parts_queue(request):
    orders = (PartsOrder.objects.select_related("job__vehicle", "job__customer")
              .prefetch_related("lines").exclude(status=PartsOrder.Status.ALL_RECEIVED))
    return render(request, "jobs/parts_queue.html", {"orders": orders})


@login_required
@require_POST
def parts_line_update(request, pk):
    line = get_object_or_404(
        PartsOrderLine.objects.select_related("order__job__vehicle"), pk=pk)
    form = PartsLineForm(request.POST, instance=line)
    if form.is_valid():
        form.save()
        # Learn confirmed part numbers into our own database. The recorded
        # number guard means re-saving the same line never inflates counts;
        # changing the number teaches the new one.
        if line.part_number and line.part_number != line.database_recorded_number:
            entry = PartsDatabaseEntry.record_confirmed(
                vehicle=line.order.job.vehicle, part_name=line.part_name,
                part_number=line.part_number, supplier=line.supplier,
                price=line.price, source=PartsDatabaseEntry.Source.PARTS_ORDER,
                notes=line.notes, user=request.user)
            if entry is not None:
                line.database_entry = entry
                line.database_recorded_number = line.part_number
                line.save(update_fields=["database_entry", "database_recorded_number"])
                messages.success(
                    request,
                    f"Learned into our parts database (confirmed "
                    f"{entry.times_confirmed}×).")
        order = line.order
        statuses = set(order.lines.values_list("status", flat=True))
        order.status = (PartsOrder.Status.ALL_RECEIVED if statuses == {"received"}
                        else PartsOrder.Status.PART_RECEIVED if "received" in statuses
                        else PartsOrder.Status.ORDERED if "ordered" in statuses
                        else PartsOrder.Status.NEW)
        order.save(update_fields=["status", "updated_at"])
        if line.status == "received":
            notify(request.user, f"Part received — {order.job.vehicle.registration}",
                   line.part_name, job=order.job)
        messages.success(request, "Parts line updated.")
    return redirect("jobs:parts_queue")


@login_required
def parts_database(request):
    """Our own parts database: search/filter everything staff have confirmed."""
    entries = PartsDatabaseEntry.objects.select_related("last_confirmed_by")
    q = request.GET.get("q", "").strip()
    make = request.GET.get("make", "").strip()
    model = request.GET.get("model", "").strip()
    area = request.GET.get("area", "").strip()
    year = request.GET.get("year", "").strip()
    if q:
        entries = entries.filter(
            Q(part_name__icontains=q) | Q(part_number__icontains=q)
            | Q(make__icontains=q) | Q(model__icontains=q)
            | Q(area__icontains=q) | Q(supplier__icontains=q))
    if make:
        entries = entries.filter(make__icontains=make)
    if model:
        entries = entries.filter(model__icontains=model)
    if area:
        entries = entries.filter(area__icontains=area)
    if year.isdigit():
        entries = entries.filter(
            Q(year_from__isnull=True) | Q(year_from__lte=int(year)),
            Q(year_to__isnull=True) | Q(year_to__gte=int(year)))
    return render(request, "jobs/parts_database.html", {
        "entries": entries[:200], "total": PartsDatabaseEntry.objects.count(),
        "q": q, "make": make, "model": model, "area": area, "year": year,
        "makes": PartsDatabaseEntry.objects.exclude(make="")
        .values_list("make", flat=True).distinct().order_by("make"),
    })


@login_required
def parts_database_add(request):
    if request.method == "POST":
        form = PartsDatabaseEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.times_confirmed = 1
            entry.last_confirmed_at = timezone.now()
            entry.last_confirmed_by = request.user
            entry.save()
            messages.success(request, "Part added to our database.")
            return redirect("jobs:parts_database")
    else:
        form = PartsDatabaseEntryForm(initial={
            "make": request.GET.get("make", ""), "model": request.GET.get("model", "")})
    return render(request, "jobs/parts_database_form.html",
                  {"form": form, "title": "Add part to our database", "entry": None})


@login_required
def parts_database_edit(request, pk):
    entry = get_object_or_404(PartsDatabaseEntry, pk=pk)
    if request.method == "POST":
        form = PartsDatabaseEntryForm(request.POST, instance=entry)
        if form.is_valid():
            form.save()
            messages.success(request, "Parts database entry updated.")
            return redirect("jobs:parts_database")
    else:
        form = PartsDatabaseEntryForm(instance=entry)
    return render(request, "jobs/parts_database_form.html",
                  {"form": form, "title": f"Edit {entry.part_name}", "entry": entry})


@login_required
def parts_database_delete(request, pk):
    entry = get_object_or_404(PartsDatabaseEntry, pk=pk)
    if request.method == "POST":
        label = str(entry)
        entry.delete()
        messages.success(request, f"Deleted from our parts database: {label}")
        return redirect("jobs:parts_database")
    return render(request, "jobs/parts_database_delete.html", {"entry": entry})


@login_required
@require_POST
def parts_database_confirm(request, pk):
    entry = get_object_or_404(PartsDatabaseEntry, pk=pk)
    entry.times_confirmed = F("times_confirmed") + 1
    entry.last_confirmed_at = timezone.now()
    entry.last_confirmed_by = request.user
    entry.save(update_fields=["times_confirmed", "last_confirmed_at",
                              "last_confirmed_by", "updated_at"])
    entry.refresh_from_db()
    messages.success(request,
                     f"{entry.part_name} confirmed again — now {entry.times_confirmed}×.")
    return redirect(request.POST.get("next") or "jobs:parts_database")


@login_required
@require_POST
def parts_database_add_to_job(request, pk, entry_pk):
    """One tap: send a suggested database part to this job's Parts queue."""
    job = get_object_or_404(job_queryset(), pk=pk)
    entry = get_object_or_404(PartsDatabaseEntry, pk=entry_pk)
    create_parts_order(request.user, job, [{
        "part_name": entry.part_name, "part_number": entry.part_number,
        "quantity": 1, "price": entry.price, "supplier": entry.supplier,
        "status": PartsOrderLine.Status.CHECK_FIRST,
        "notes": (f"From our parts database — confirmed {entry.times_confirmed}× "
                  f"({entry.get_source_display()}). "
                  f"Confirm against VIN {job.vehicle.vin or '(no VIN saved)'} "
                  f"before ordering. {entry.notes}").strip(),
        "database_entry": entry,
    }], "Our parts database")
    PartsDatabaseEntry.objects.filter(pk=entry.pk).update(
        times_used=F("times_used") + 1)
    messages.success(
        request,
        f"{entry.part_name} sent to Parts as “check first” — confirm against "
        f"the VIN before ordering.")
    return redirect(job.get_absolute_url())


@login_required
def paint_list(request):
    jobs = job_queryset().filter(status__in=[RepairJob.Status.PAINT, RepairJob.Status.IN_REPAIR,
                                             RepairJob.Status.QUALITY_CHECK])
    return render(request, "jobs/paint_list.html", {"jobs": jobs})


@login_required
def paint_edit(request, pk):
    job = get_object_or_404(job_queryset(), pk=pk)
    paint, _ = PaintInfo.objects.get_or_create(
        job=job, defaults={"colour_code": job.vehicle.colour_code, "colour_name": job.vehicle.colour})
    if request.method == "POST":
        form = PaintInfoForm(request.POST, instance=paint)
        if form.is_valid():
            form.save()
            if paint.colour_code and job.vehicle.colour_code != paint.colour_code:
                job.vehicle.colour_code = paint.colour_code
                job.vehicle.save(update_fields=["colour_code"])
            notify(request.user, f"Paint update — {job.vehicle.registration}",
                   f"Colour code {paint.colour_code or '—'}, variant {paint.mixit_variant or paint.sikkens_variant or '—'}",
                   job=job, department="paint")
            messages.success(request, "Paint details saved — pop note sent to staff.")
            return redirect(job.get_absolute_url())
    else:
        form = PaintInfoForm(instance=paint)
    return render(request, "jobs/paint_form.html", {"job": job, "form": form, "paint": paint})


DEMO_PAINT = {
    "colour_code": "DEMO",
    "colour_name": "Deep Blue Pearl",
    "finish": "pearl",
    "sikkens_variant": "Demo variant — confirm in MIXIT",
    "mixit_formula": "Demo formula (MIXIT loaded)",
    "mixit_variant": "Demo variant",
    "blend_panels": "Blend into rear door (demo)",
}


@login_required
def spray_glasses(request, pk=None):
    """Spray Glasses HUD model, linked to a job's paint info when given one.

    This is the software model of what the painter would see through smart
    glasses; real glasses need camera/sensors and booth testing.
    """
    job = get_object_or_404(job_queryset(), pk=pk) if pk else None
    paint = None
    if job is not None:
        paint = PaintInfo.objects.filter(job=job).first()
    values = {
        "colour_code": (paint.colour_code if paint else "") or (job.vehicle.colour_code if job else ""),
        "colour_name": (paint.colour_name if paint else "") or (job.vehicle.colour if job else ""),
        "finish": paint.finish if paint else "",
        "sikkens_variant": paint.sikkens_variant if paint else "",
        "mixit_formula": paint.mixit_formula if paint else "",
        "mixit_variant": paint.mixit_variant if paint else "",
        "blend_panels": paint.blend_panels if paint else "",
    }
    is_demo_paint = not any(values.values())
    if is_demo_paint:
        values = dict(DEMO_PAINT)
    return render(request, "jobs/spray_glasses.html", {
        "job": job, "paint": paint, "paint_values": values,
        "is_demo_paint": is_demo_paint,
    })


@login_required
def photo_add(request, pk):
    job = get_object_or_404(job_queryset(), pk=pk)
    if request.method == "POST":
        form = JobPhotoForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.save(commit=False)
            photo.job, photo.uploaded_by = job, request.user
            photo.uploaded_by_name = request.user.get_full_name() or request.user.username
            photo.save()
            notify(request.user, f"Photo added — {job.vehicle.registration}",
                   f"{photo.get_stage_display()}: {photo.caption}", job=job)
            messages.success(request, "Photo uploaded.")
            return redirect(job.get_absolute_url() + "#photos")
    else:
        form = JobPhotoForm()
    return render(request, "jobs/photo_form.html", {"job": job, "form": form})


@login_required
def sign_off(request, pk):
    job = get_object_or_404(job_queryset(), pk=pk)
    current = job.signoffs.filter(is_current=True).first()
    if request.method == "POST":
        form = SignOffForm(request.POST)
        if form.is_valid():
            if current and not form.cleaned_data["supersede_reason"]:
                form.add_error("supersede_reason",
                               "This job is already signed off. Give a reason to replace the sign-off.")
            else:
                signoff = form.save(commit=False)
                signoff.job, signoff.signed_by = job, request.user
                if current:
                    job.signoffs.filter(is_current=True).update(is_current=False)
                signoff.save()
                if form.cleaned_data["move_to_ready"] and job.status != RepairJob.Status.COLLECTED:
                    job.status = RepairJob.Status.READY
                    job.save(update_fields=["status"])
                notify(request.user, f"Signed off — {job.vehicle.registration}",
                       f"Work complete to standard, signed by {signoff.technician_name}.", job=job)
                messages.success(request, "Job signed off.")
                return redirect(job.get_absolute_url() + "#signoff")
    else:
        profile = getattr(request.user, "technician_profile", None)
        form = SignOffForm(initial={
            "technician": profile, "technician_name": profile.name if profile else
            (request.user.get_full_name() or request.user.username)})
    return render(request, "jobs/signoff.html", {"job": job, "form": form, "current": current})


@login_required
def pop_notes(request):
    notes = PopNote.objects.select_related("job__vehicle").prefetch_related("seen_by")
    if request.GET.get("unread"):
        notes = notes.exclude(seen_by=request.user)
    if request.method == "POST":
        form = PopNoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.created_by = request.user
            note.created_by_name = request.user.get_full_name() or request.user.username
            note.save()
            note.seen_by.add(request.user)
            messages.success(request, "Pop note posted to staff.")
            return redirect("jobs:pop_notes")
    else:
        form = PopNoteForm()
    return render(request, "jobs/pop_notes.html", {"notes": notes[:100], "form": form})


@login_required
@require_POST
def pop_note_seen(request, pk):
    note = get_object_or_404(PopNote, pk=pk)
    note.seen_by.add(request.user)
    return redirect(request.POST.get("next") or "jobs:pop_notes")


@login_required
def job_label(request, pk):
    """Print-friendly QR label for a job (windscreen / job card)."""
    job = get_object_or_404(job_queryset(), pk=pk)
    return render(request, "jobs/job_label.html", {
        "job": job, "job_qr_svg": job_qr_svg(job, scale=8),
        "job_qr_payload": job_qr_payload(job),
    })


def _scan_matches(parsed):
    """Jobs/vehicles matching a parsed scan, by job code, VIN or reg."""
    jobs = job_queryset()
    matched_jobs, matched_vehicle = [], None
    if parsed["job_id"]:
        matched_jobs = list(jobs.filter(pk=parsed["job_id"]))
    if not matched_jobs and (parsed["vin"] or parsed["registration"]):
        vehicle_q = Q()
        if parsed["vin"]:
            vehicle_q |= Q(vin__iexact=parsed["vin"])
        if parsed["registration"]:
            vehicle_q |= Q(registration__iexact=parsed["registration"])
        matched_vehicle = (Vehicle.objects.select_related("customer")
                           .filter(vehicle_q).first())
        if matched_vehicle is not None:
            matched_jobs = list(
                jobs.filter(vehicle=matched_vehicle)
                .order_by("-created_at")[:5])
    elif matched_jobs:
        matched_vehicle = matched_jobs[0].vehicle
    return matched_jobs, matched_vehicle


@login_required
def scan_code(request):
    """Scan a vehicle/part QR or barcode and choose what to do with it.

    Camera scanning (BarcodeDetector) and photo decode happen in the
    browser and fill the code box; parsing and every save happen here,
    only after staff pick an action. Nothing is auto-overwritten.
    """
    parsed = parse_scan(request.POST.get("code", "") or request.GET.get("code", ""))
    if request.method == "POST" and request.POST.get("action"):
        return _scan_action(request, parsed)
    matched_jobs, matched_vehicle = _scan_matches(parsed) if parsed["raw"] else ([], None)
    open_jobs = (job_queryset().filter(status__in=RepairJob.OPEN_STATUSES)
                 .order_by("vehicle__registration")[:100])
    return render(request, "jobs/scan.html", {
        "parsed": parsed, "matched_jobs": matched_jobs,
        "matched_vehicle": matched_vehicle, "open_jobs": open_jobs,
    })


def _scan_action(request, parsed):
    action = request.POST.get("action", "")
    job = None
    if request.POST.get("job_id", "").isdigit():
        job = get_object_or_404(job_queryset(), pk=int(request.POST["job_id"]))

    if action == "open_job" and job is not None:
        return redirect(job.get_absolute_url())

    if action == "add_part" and job is not None and parsed["part_number"]:
        part_name = request.POST.get("part_name", "").strip() or parsed["part_number"]
        entry = PartsDatabaseEntry.record_confirmed(
            vehicle=job.vehicle, part_name=part_name,
            part_number=parsed["part_number"],
            source=PartsDatabaseEntry.Source.PART_ITSELF,
            notes="Scanned from a label in MJBodyshop.", user=request.user)
        create_parts_order(request.user, job, [{
            "part_name": part_name, "part_number": parsed["part_number"],
            "quantity": 1, "status": PartsOrderLine.Status.CHECK_FIRST,
            "notes": "Scanned from a label — confirm against the VIN before ordering.",
            "database_entry": entry}], "QR/barcode scan")
        messages.success(
            request,
            f"{parsed['part_number']} sent to Parts as “check first” for "
            f"{job.vehicle.registration} and learned into our parts database.")
        return redirect(job.get_absolute_url())

    if action == "add_part_database" and parsed["part_number"]:
        entry = PartsDatabaseEntry.record_confirmed(
            make=request.POST.get("make", ""), model=request.POST.get("model", ""),
            part_name=request.POST.get("part_name", "").strip() or parsed["part_number"],
            part_number=parsed["part_number"],
            source=PartsDatabaseEntry.Source.PART_ITSELF,
            notes="Scanned from a label in MJBodyshop.", user=request.user)
        messages.success(
            request,
            f"{entry.part_number} saved to our parts database "
            f"(confirmed {entry.times_confirmed}×).")
        return redirect("jobs:parts_database")

    if action == "save_colour" and job is not None and parsed["colour_code"]:
        paint, _ = PaintInfo.objects.get_or_create(job=job)
        old = paint.colour_code or job.vehicle.colour_code
        paint.colour_code = parsed["colour_code"]
        paint.save(update_fields=["colour_code", "updated_at"])
        job.vehicle.colour_code = parsed["colour_code"]
        job.vehicle.save(update_fields=["colour_code"])
        notify(request.user, f"Colour code scanned — {job.vehicle.registration}",
               f"Colour code {parsed['colour_code']}"
               + (f" (was {old})" if old and old != parsed["colour_code"] else ""),
               job=job, department="paint")
        messages.success(
            request,
            f"Colour code {parsed['colour_code']} saved to "
            f"{job.vehicle.registration} — pop note sent to paint.")
        return redirect(job.get_absolute_url())

    if action == "save_vin" and job is not None and parsed["vin"]:
        old = job.vehicle.vin
        job.vehicle.vin = parsed["vin"]
        job.vehicle.save(update_fields=["vin"])
        messages.success(
            request,
            f"VIN {parsed['vin']} saved to {job.vehicle.registration}"
            + (f" (was {old})." if old and old != parsed["vin"] else "."))
        return redirect(job.get_absolute_url())

    messages.error(request, "Nothing saved — pick a job and an action for this scan.")
    return redirect("jobs:scan")
