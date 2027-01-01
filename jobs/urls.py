from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("jobs/", views.JobListView.as_view(), name="list"),
    path("jobs/new/", views.JobCreateView.as_view(), name="create"),
    path("jobs/<int:pk>/", views.JobDetailView.as_view(), name="detail"),
    path("jobs/<int:pk>/edit/", views.JobUpdateView.as_view(), name="update"),
    path("jobs/<int:pk>/whistle/", views.whistle_raise, name="whistle_raise"),
    path("jobs/<int:pk>/whistle/ack/", views.whistle_ack, name="whistle_ack"),
    path("jobs/<int:pk>/damage/", views.damage_checker, name="damage"),
    path("jobs/<int:pk>/catalogue/", views.catalogue_add, name="catalogue"),
    path("jobs/<int:pk>/paint/", views.paint_edit, name="paint_edit"),
    path("jobs/<int:pk>/spray-glasses/", views.spray_glasses, name="spray_glasses"),
    path("spray-glasses/", views.spray_glasses, name="spray_glasses_demo"),
    path("scan/", views.scan_code, name="scan"),
    path("jobs/<int:pk>/label/", views.job_label, name="job_label"),
    path("jobs/<int:pk>/photos/add/", views.photo_add, name="photo_add"),
    path("jobs/<int:pk>/sign-off/", views.sign_off, name="sign_off"),
    path("predicted-parts/<int:pk>/tick/", views.tick_predicted_part, name="tick_part"),
    path("parts/", views.parts_queue, name="parts_queue"),
    path("parts/lines/<int:pk>/", views.parts_line_update, name="parts_line_update"),
    path("parts-database/", views.parts_database, name="parts_database"),
    path("parts-database/add/", views.parts_database_add, name="parts_database_add"),
    path("parts-database/<int:pk>/edit/", views.parts_database_edit, name="parts_database_edit"),
    path("parts-database/<int:pk>/delete/", views.parts_database_delete, name="parts_database_delete"),
    path("parts-database/<int:pk>/confirm/", views.parts_database_confirm, name="parts_database_confirm"),
    path("jobs/<int:pk>/parts-database/<int:entry_pk>/add/",
         views.parts_database_add_to_job, name="parts_database_add_to_job"),
    path("paint/", views.paint_list, name="paint_list"),
    path("pop-notes/", views.pop_notes, name="pop_notes"),
    path("pop-notes/<int:pk>/seen/", views.pop_note_seen, name="pop_note_seen"),
    path("customers/new/", views.CustomerCreateView.as_view(), name="customer_create"),
    path("vehicles/new/", views.VehicleCreateView.as_view(), name="vehicle_create"),
    path("technicians/new/", views.TechnicianCreateView.as_view(), name="technician_create"),
]
