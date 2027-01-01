from django import forms

from .damage import AREAS, SIGNS
from .models import (
    CataloguePart, Customer, DamageAssessment, JobPhoto, PaintInfo, PopNote,
    PartsDatabaseEntry, PartsOrderLine, RepairJob, SignOff, Technician, Vehicle,
)


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["name", "phone", "email", "notes"]


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ["customer", "registration", "vin", "make", "model", "trim", "colour", "colour_code", "year"]


class TechnicianForm(forms.ModelForm):
    class Meta:
        model = Technician
        fields = ["user", "name", "department", "role", "active"]


class RepairJobForm(forms.ModelForm):
    class Meta:
        model = RepairJob
        fields = ["customer", "vehicle", "technician", "status", "priority",
                  "booked_in_date", "due_date", "insurer", "claim_reference",
                  "damage_description", "notes", "designated_minutes"]
        widgets = {
            "booked_in_date": forms.DateInput(attrs={"type": "date"}),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "damage_description": forms.Textarea(attrs={"rows": 4}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        cleaned = super().clean()
        customer, vehicle = cleaned.get("customer"), cleaned.get("vehicle")
        if customer and vehicle and vehicle.customer_id != customer.pk:
            self.add_error("vehicle", "This vehicle does not belong to the selected customer.")
        booked, due = cleaned.get("booked_in_date"), cleaned.get("due_date")
        if booked and due and due < booked:
            self.add_error("due_date", "Due date cannot be before the booked-in date.")
        return cleaned


class DamageForm(forms.Form):
    area = forms.ChoiceField(choices=AREAS)
    severity = forms.ChoiceField(choices=DamageAssessment.Severity.choices)
    visible_damage = forms.MultipleChoiceField(
        choices=SIGNS, required=False, widget=forms.CheckboxSelectMultiple,
        label="Visible damage / symptoms")
    auto_order = forms.BooleanField(
        required=False, initial=True,
        label="Auto-order likely + possible parts to the Parts Department")


class CataloguePartForm(forms.ModelForm):
    send_to_parts = forms.BooleanField(required=False, initial=True,
                                       label="Send straight to Parts Department queue")
    save_to_database = forms.BooleanField(
        required=False, initial=True,
        label="Save to our parts database (learns for the next similar car)")
    database_source = forms.ChoiceField(
        required=False, initial=PartsDatabaseEntry.Source.PUBLIC_CATALOGUE,
        choices=[c for c in PartsDatabaseEntry.Source.choices
                 if c[0] != PartsDatabaseEntry.Source.DEMO],
        label="How was this part number confirmed?")

    class Meta:
        model = CataloguePart
        fields = ["area", "part_name", "part_number", "quantity", "price", "supplier",
                  "diagram_ref", "diagram_url", "diagram_image", "notes"]


class PartsDatabaseEntryForm(forms.ModelForm):
    class Meta:
        model = PartsDatabaseEntry
        fields = ["make", "model", "year_from", "year_to", "area", "side",
                  "part_name", "part_number", "supplier", "price", "source", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class PartsLineForm(forms.ModelForm):
    class Meta:
        model = PartsOrderLine
        fields = ["part_name", "part_number", "quantity", "price", "supplier", "eta", "status", "diagram_ref", "notes"]
        widgets = {"eta": forms.DateInput(attrs={"type": "date"})}


class PaintInfoForm(forms.ModelForm):
    class Meta:
        model = PaintInfo
        fields = ["colour_code", "colour_name", "finish", "sikkens_variant", "mixit_formula",
                  "mixit_variant", "mixit_checked_date", "mixit_checked_by",
                  "spray_out_status", "blend_panels", "painter_notes"]
        widgets = {"mixit_checked_date": forms.DateInput(attrs={"type": "date"}),
                   "painter_notes": forms.Textarea(attrs={"rows": 3})}


class JobPhotoForm(forms.ModelForm):
    class Meta:
        model = JobPhoto
        fields = ["image", "stage", "caption"]


class SignOffForm(forms.ModelForm):
    move_to_ready = forms.BooleanField(required=False, initial=True,
                                       label="Move job to Ready to collect")

    class Meta:
        model = SignOff
        fields = ["technician", "technician_name"] + SignOff.CHECKLIST_FIELDS + [
            "notes", "signature", "customer_name", "customer_signature", "supersede_reason"]
        widgets = {"signature": forms.HiddenInput(), "customer_signature": forms.HiddenInput(),
                   "notes": forms.Textarea(attrs={"rows": 3})}

    def clean_signature(self):
        sig = self.cleaned_data.get("signature", "")
        if not sig.startswith("data:image/"):
            raise forms.ValidationError("Please sign in the signature box to sign off the job.")
        return sig


class PopNoteForm(forms.ModelForm):
    class Meta:
        model = PopNote
        fields = ["title", "body", "department", "job"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
