# Body Shop App

A job-organising app for accident repair workshops, built from paint-shop floor experience.

**The idea, in Michael's words: eliminate the problems caused by human communication.**

Most bodyshop problems aren't the repair itself — they're someone not being told the parts are in, the colour code not reaching paint, or a job moving stage and nobody knowing. This app puts the same information in front of every employee, at the same time, and shows who has actually read it.

## What it does

- **Job board** — jobs by repair stage (booked in, awaiting approval, awaiting parts, in repair, paint, quality check, ready to collect), with due dates, priorities, customers, vehicles and technicians.
- **Damage checker** — tap where the car was hit, set the severity and tick the visible damage. It predicts likely hidden broken parts, ranked *likely / possible / check on strip*, with reasons, safety warnings and next steps such as ADAS recalibration and wheel alignment.
- **Parts catalogue lookup** — enter reg/VIN, make, model, year, trim and the area/system (bumpers, doors, lamps, cooling, suspension, SRS, ADAS, clips and more), then open the right external manufacturer/parts catalogue diagram (7zap, Partsouq, Catcar, RealOEM for BMW/Mini, ETKA diagram search for VW Group, PartsLink24, plus diagram searches built from the car). Manufacturer diagrams are licensed, so they open in the external catalogue rather than being bundled for every car in Europe. Save the exact part name, part number, quantity, price, supplier, diagram/position reference and a diagram screenshot, and it flows into the Parts Department queue. Always confirm the part number against the VIN before ordering.
- **Automatic parts ordering** — predicted parts can be sent straight to a Parts Department queue (to order → ordered → received → fitted), with quantities, part numbers, supplier and ETA. Orders can be emailed, copied, printed or exported as CSV.
- **Colour code + Sikkens Autowave 2.0 variant checker** — the vehicle colour code sits on every job and in a Paint tab for all staff. Enter how the car compares with the standard variant (lighter/darker, redder/yellower/bluer/greener, flake, tri-coat) and it recommends which variant to start with, with groundcoat, spray-out card and blending steps. It is a starting point from your observations, not the Sikkens formula — always confirm with the variant deck and a spray-out card before painting.
- **Sikkens MIXIT linking** — from the Paint tab and from any job, **Open MIXIT** goes to AkzoNobel's MIXIT cloud colour lookup (app.mixitcloud.com), with links to the MIXIT Android and iOS apps and the Sikkens colour page. **Copy colour code for MIXIT** copies the make, model, year, colour code and variant ready to paste into MIXIT search. Full MIXIT features need an AkzoNobel/Sikkens login/licence, so MIXIT opens in its own app/site rather than inside this app. Record the MIXIT formula name/code, variant chosen, date checked and checked-by back on the job — it shows to all staff and pops a note when saved. Always confirm the formula/variant in MIXIT and with a spray-out card before painting.
- **Job photos** — technicians add photos per job from camera or files, tagged by stage (arrival/before, strip-down, repair in progress, paint, quality check, complete/after), with caption, who uploaded them and date/time. Thumbnail gallery with stage filter and tap-to-view, photo count on the job board, and a pop-up note to staff when photos are added. Photos are shrunk before saving, but browser storage is limited — export a backup after adding important photos.
- **Completion sign-off with signature** — quality checklist (repair to standard, paint finish/colour match, panel gaps, lights/sensors/ADAS, road test, valet, parts fitted as ordered) with Done/N/A, notes, technician name and a finger/mouse signature pad, plus an optional customer collection signature. A signed sign-off is locked; a new one needs a reason and the history is kept. Signing off pops a note to all staff and can move the job to Ready to collect. Print or copy a job summary with photo thumbnails and signatures.
- **Pop-up notes for every employee** — each person picks their name; new parts orders, paint codes/variants, job moves and parts arriving pop up and land in an Updates list where each person taps *Seen*, so you can see exactly who has read what.

## How to run it

Open the folder in VS Code, then open `index.html` in any browser (or use the Live Server extension). No internet or installation needed — `index.html` loads `style.css` and `script.js` from the same folder, so keep the three files together. Entries save in that browser's local storage on that device; use the export backup in **Help & backup** to move data between devices.

## Files

- `index.html` — page structure
- `style.css` — all styling
- `script.js` — all app logic (job board, damage checker, parts catalogue lookup, parts ordering, paint variant checker, job photos, sign-off signatures, pop-up notes)

## Honest status

Working prototype, built and tested offline. As a local front-end it can't sync between different phones/computers by itself — a shared online version (Django back end) is the next step for a whole workshop using it together.

## Built by

Michael Jacobs — paint technician/supervisor studying full-stack software development (Python, Django, JavaScript).
