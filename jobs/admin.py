from django.contrib import admin

from .models import (
    CataloguePart, Customer, DamageAssessment, JobPhoto, PaintInfo, PopNote,
    PartsDatabaseEntry, PartsOrder, PartsOrderLine, PredictedPart, RepairJob,
    SignOff, Technician, Vehicle,
)


class PredictedPartInline(admin.TabularInline):
    model = PredictedPart
    extra = 0


class PartsLineInline(admin.TabularInline):
    model = PartsOrderLine
    extra = 0


class JobPhotoInline(admin.TabularInline):
    model = JobPhoto
    extra = 0
    readonly_fields = ["created_at"]


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "email"]
    search_fields = ["name", "phone", "email"]


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ["registration", "make", "model", "trim", "colour_code", "customer"]
    list_filter = ["make"]
    search_fields = ["registration", "vin", "make", "model", "customer__name"]


@admin.register(Technician)
class TechnicianAdmin(admin.ModelAdmin):
    list_display = ["name", "department", "role", "user", "active"]
    list_filter = ["active", "department", "role"]
    search_fields = ["name", "role"]


@admin.register(RepairJob)
class RepairJobAdmin(admin.ModelAdmin):
    list_display = ["id", "vehicle", "customer", "status", "priority", "technician",
                    "due_date", "designated_minutes", "whistle_reason", "whistle_at"]
    list_filter = ["status", "priority", "technician", "whistle_reason"]
    readonly_fields = ["stage_started_at", "whistle_by", "whistle_by_name",
                       "whistle_at", "whistle_ack_by", "whistle_ack_by_name",
                       "whistle_ack_at", "overrun_whistled_at"]
    search_fields = ["vehicle__registration", "vehicle__vin", "customer__name", "claim_reference", "insurer"]
    date_hierarchy = "due_date"
    inlines = [JobPhotoInline]


@admin.register(DamageAssessment)
class DamageAssessmentAdmin(admin.ModelAdmin):
    list_display = ["job", "area_label", "severity", "created_by", "created_at"]
    list_filter = ["severity", "area"]
    inlines = [PredictedPartInline]


@admin.register(PartsOrder)
class PartsOrderAdmin(admin.ModelAdmin):
    list_display = ["id", "job", "source", "status", "created_at"]
    list_filter = ["status"]
    search_fields = ["job__vehicle__registration", "source"]
    inlines = [PartsLineInline]


@admin.register(CataloguePart)
class CataloguePartAdmin(admin.ModelAdmin):
    list_display = ["part_name", "part_number", "job", "supplier", "sent_to_parts"]
    search_fields = ["part_name", "part_number", "job__vehicle__registration"]


@admin.register(PaintInfo)
class PaintInfoAdmin(admin.ModelAdmin):
    list_display = ["job", "colour_code", "sikkens_variant", "mixit_formula", "spray_out_status"]
    search_fields = ["colour_code", "mixit_formula", "job__vehicle__registration"]


@admin.register(JobPhoto)
class JobPhotoAdmin(admin.ModelAdmin):
    list_display = ["job", "stage", "caption", "uploaded_by_name", "created_at"]
    list_filter = ["stage"]


@admin.register(SignOff)
class SignOffAdmin(admin.ModelAdmin):
    list_display = ["job", "technician_name", "is_current", "signed_at"]
    list_filter = ["is_current"]
    readonly_fields = [f.name for f in SignOff._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(PopNote)
class PopNoteAdmin(admin.ModelAdmin):
    list_display = ["title", "department", "job", "created_by_name", "created_at"]
    list_filter = ["department"]
    filter_horizontal = ["seen_by"]


@admin.register(PartsDatabaseEntry)
class PartsDatabaseEntryAdmin(admin.ModelAdmin):
    list_display = ["part_name", "part_number", "make", "model", "year_from",
                    "year_to", "area", "times_confirmed", "times_used", "source"]
    list_filter = ["make", "source", "side"]
    search_fields = ["part_name", "part_number", "make", "model", "area", "supplier"]
    readonly_fields = ["times_confirmed", "times_used", "last_confirmed_at",
                       "created_at", "updated_at"]
