# MJBodyshop — Django version

A full working Python/Django body shop job organiser, built to, in Michael's
words, **"eliminate the problems between human communication"**: parts aren't
ordered, the colour code doesn't reach paint, a job moves stage and nobody
knows. Everything is visible to every employee, with pop-up notes for new
information.

This version runs on a **computer** (or a server). It is not a phone app —
the phone-friendly versions are the in-chat preview and `body-shop-app.html`.

## What it does

- **Staff logins** — only logged-in staff see data. Role groups: Manager,
  Technician, Paint, Parts, Reception. Michael is the **superuser** and
  controls users and data in Django admin (`/admin/`).
- **Job board** by stage (booked in → ready to collect), open/due-today/
  overdue counts, search, customers/vehicles (reg, VIN, trim, colour code)/
  technicians, priorities, due dates, insurer and claim reference.
- **Damage checker** — where the car was hit, severity, visible damage;
  predicts hidden parts ranked likely / possible / check on strip, with
  reasons, safety warnings and next steps (ADAS recalibration, alignment…).
  Tick parts off on strip-down. Saving can **auto-order** likely + possible
  parts straight to the Parts Department queue.
- **Parts Department queue** — order lines with part number, quantity, price,
  supplier, ETA and status (to order → ordered → received).
- **Parts catalogue** — exact part numbers from external manufacturer-diagram
  catalogues (7zap, Partsouq, Catcar, RealOEM for BMW/Mini, ETKA search for
  VW Group, PartsLink24 trade login), flowing into the parts queue.
  Diagrams are licensed by manufacturers, so they open in the external
  catalogue; always confirm the part number against the VIN.
- **Our own parts database** 🧠 — MJBodyshop's own knowledge base, learned
  from every part number staff actually confirm (supplier invoice, the part
  itself, a public catalogue, manual entry). Saving a confirmed part on a
  job's catalogue page or in the Parts Dept queue upserts it by
  make/model/part number and counts confirmations, so the database grows
  with every job. The next similar car gets matching suggestions on the job
  and catalogue pages showing times confirmed/used and the source, so staff
  can judge how much to trust each one, with one tap to send it to Parts as
  "check first". Search/filter the whole database by make, model, year,
  area, part name or number; add/edit entries manually, confirm again, or
  delete with a warning. No licensed catalogue data (e.g. PartsLink24) is
  bundled, copied or scraped — this is knowledge the workshop owns. Still
  confirm against the VIN before ordering.
- **Paint & Sikkens MIXIT** — colour code, finish, Sikkens Autowave 2.0
  variant, MIXIT formula/variant/date/checked-by, spray-out status, blend
  panels. One tap opens MIXIT (your own AkzoNobel login — never share your
  password) and copies the colour code ready to paste into MIXIT search.
  Confirm in MIXIT and with a spray-out card before painting.
- **Spray Glasses** 👓 — Michael's smart-glasses idea, built into MJBodyshop
  (not a separate app): open it from any job or the Paint list and the
  painter's-eye HUD shows that job's real colour code/name, Sikkens
  Autowave 2.0 variant, MIXIT formula/variant and blend panels (clearly
  labelled demo paint when a job has none saved yet). It simulates live
  coverage %, film build in µm, gun distance/angle/speed controls, pass
  guides with 50% overlap, blend zone, basecoat/clearcoat switching and a
  glasses coach calling run risk, dry spray, tilted gun and thin film —
  plus the **dent detector**: a scan sweeps reflection stripes over the
  panel, rings three dents (D1 38 mm, D2 120 mm crease, D3 18 mm) with
  repair calls (PDR vs filler + re-prime), and marking them repaired
  unlocks basecoat. Honest limit: this is the software model of what the
  painter would see; real glasses need a camera/sensors and testing in a
  booth before they can track real coverage.
- **QR / barcode scanning** 📷 — the Scan page reads vehicle VIN plates,
  door-shut stickers and parts labels with the phone camera
  (BarcodeDetector where the browser supports it — Chrome/Android works
  best), a photo upload, or typing/pasting the code. It recognises VINs,
  registrations, colour codes, part numbers and links, opens the matching
  job by VIN/reg, and — only when staff choose — sends a scanned part
  number to Parts as "check first" (learning it into our parts database),
  saves a colour code to the job's paint info, or prefills a new vehicle.
  Nothing is saved or overwritten automatically. Every job also has a
  printable **QR label** (windscreen/job card); scanning it in the Scan
  page jumps straight to that job. Honest limits: not every car has a
  readable code, some stickers are plain text, and camera scanning needs
  camera permission (and HTTPS or localhost in most browsers). QR labels
  are generated with `segno`, a small pure-Python package with no
  dependencies of its own — the one added requirement, because reliable
  QR generation is essential for the labels.
- **Photos per job** — technicians upload arrival/strip/repair/paint/quality
  check/complete photos with captions; stored on the server, visible to all.
- **Sign-off signature** — quality checklist, then the technician signs on
  screen to say the work is complete to standard (optional customer
  collection signature). Sign-offs are locked; replacing one needs a reason
  and the history is kept. Signing off can move the job to Ready to collect.
- **Pop notes** — new jobs, stage moves, parts orders/arrivals, paint
  updates, photos and sign-offs pop up for staff, with unread badge and
  seen-by tracking. Anyone can post a note to everyone or one department.
- **Whistle + designated stage time** 🟡 — every job card (board, list and
  job page) has a yellow **Whistle — I need help** button. One tap on a
  reason (Need a hand / Stuck / Waiting on parts / Paint problem / Over
  time) pops a note to everyone with who, registration, stage and time,
  and the job shows a pulsing whistle badge until someone taps
  **"I'm on it"** (who acknowledged, and when, is recorded and popped
  back). Each stage also has a **designated (allowed) time** — defaults:
  booked in 60 mins, awaiting approval 4 hrs, awaiting parts 8 hrs, in
  repair 4 hrs, paint 90 mins, quality check 60 mins, ready to collect
  2 hrs — editable per job in Edit job (0 turns the timer off). The card
  timer runs green, amber from 80% of the allowance, then red when over;
  going over **auto-whistles once** ("⏰ WHISTLE — REG is X mins over its
  Paint time") with no duplicates on refresh. Moving stage restarts the
  timer with the new stage's default (a custom time typed in the same
  edit is kept). Honest limit: whistles are in-app pop notes only — no
  phone push notifications — and the over-time check runs when staff open
  the board, job list or a job, so a closed app whistles on next open.
- **Django admin** for every record, with search, filters and inlines.

## Run it on your computer

You need Python 3.10 or newer.

```bash
cd accident-repair-jobs
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_roles
python manage.py createsuperuser --username michael --email michaeljib87@gmail.com
python manage.py runserver
```

`createsuperuser` asks **you** to type your own password — nobody else sets
or knows it. That account is the superuser: full control in the app and at
<http://127.0.0.1:8000/admin/>, where you add staff users and put them in the
Manager / Technician / Paint / Parts / Reception groups.

Then open <http://127.0.0.1:8000/> and log in.

Optional fictional demo data (clearly labelled DEMO, creates no user or
password):

```bash
python manage.py seed_demo
```

## Run the tests

```bash
python manage.py test
```

## Project structure

- `config/` — settings and root URLs (login/logout, admin, media)
- `jobs/models.py` — customers, vehicles, technicians, jobs, damage
  assessments, parts orders, catalogue parts, our parts database
  (`PartsDatabaseEntry` — learned from confirmed parts), paint info, photos,
  sign-offs, pop notes
- `jobs/damage.py` — damage-to-parts prediction rules
- `jobs/scan.py` — QR/barcode scan parsing (job codes, VIN, registration,
  colour code, part number) and job QR label payloads
- `jobs/views.py`, `jobs/templates/` — board, job detail, damage checker,
  parts queue, parts database + suggestions, paint, Spray Glasses HUD +
  dent detector
  (`jobs/templates/jobs/spray_glasses.html`), photos, sign-off signature
  pad, pop notes
- `jobs/management/commands/setup_roles.py` — staff role groups
- `jobs/management/commands/seed_demo.py` — fictional demo data

## Before using it with real customer data / whole workshop

This runs as a local development server. For the whole workshop on phones
and computers at once it needs proper hosting: a production web server and
database, `DJANGO_SECRET_KEY` set in the environment, `DJANGO_DEBUG=0`,
`DJANGO_ALLOWED_HOSTS` set to your domain, HTTPS, media/photo storage and
backups. Photos and signatures are stored on the server disk (`media/`),
so back that folder up with the database.
