"""Damage-to-parts prediction rules, ported from the MJBodyshop app (script.js).

A prediction is a starting point for strip-down, not a guarantee: parts are
ranked likely / possible / check on strip, each with a reason.
"""
import re

AREAS = [
    ("front", "Front centre"), ("frontL", "Front left corner"), ("frontR", "Front right corner"),
    ("rear", "Rear centre"), ("rearL", "Rear left corner"), ("rearR", "Rear right corner"),
    ("left", "Left side"), ("right", "Right side"), ("roof", "Roof / rollover"),
    ("under", "Underbody / kerb strike"),
]
SIGNS = [
    ("bumper", "Bumper cracked / displaced"), ("lamp", "Lamp cracked, loose or misaligned"),
    ("gaps", "Panel gaps uneven / panels pushed in"), ("shut", "Bonnet, boot or door won't shut properly"),
    ("wheel", "Wheel / tyre damaged"), ("steering", "Steering off-centre or pulling"),
    ("leak", "Fluid leak (coolant / oil / washer)"), ("airbag", "Airbag deployed or SRS warning light"),
    ("adas", "Parking sensor / camera / ADAS fault"), ("glass", "Glass cracked"),
    ("ride", "Ride height uneven / suspension noise"),
]
LEVEL_RANK = {"likely": 3, "possible": 2, "check": 1}


def predict(area, severity, signs):
    signs = set(signs or [])
    parts, warnings, steps = {}, [], []

    def add(part, level, why):
        if part not in parts or LEVEL_RANK[level] > LEVEL_RANK[parts[part]["level"]]:
            parts[part] = {"part": part, "level": level, "why": why}

    front, rear = area.startswith("front"), area.startswith("rear")
    side = area in ("left", "right")
    corner = area in ("frontL", "frontR", "rearL", "rearR")
    s_name = "left" if ("L" in area or area == "left") else "right" if ("R" in area or area == "right") else ""

    if front:
        add("Front bumper cover + lower grille", "likely", "First point of contact; tabs and lower edge often split behind the visible scuff")
        add("Bumper reinforcer / crash bar", "possible", "Absorbs the load behind the cover — check for bend or cracked mounts")
        add("Bumper brackets, clips & fixings", "likely", "Sacrificial clips shear even in light hits")
        add("Energy absorber (foam)", "possible", "Crushes once and does not recover")
        add("Headlamp mounting tabs / brackets", "possible", "Lamps crack at hidden rear mounts")
        add("Front panel / slam panel", "check", "Check alignment with bonnet and lamp gaps")
        add("Radiator / condenser pack mounts", "check", "Pushed-back packs crack plastic end tanks and mounts")
        add("Wheel-arch liner & undertray", "possible", "Often torn at fixing points behind the bumper")
        add("Parking sensors, wiring & washer jets", "check", "Sensors sit in the bumper; looms get pinched")
    if corner and front:
        add(f"{s_name} front wing + liner", "possible", "Corner load travels into the wing and A-post area")
        add(f"{s_name} headlamp unit", "possible", "Corner hits load the lamp body and adjusters")
        add("Washer bottle / pump (if that side)", "check", "Commonly mounted behind a front corner")
        add("Fog lamp / DRL + bracket", "possible", "Low corner parts take direct load")
    if rear:
        add("Rear bumper cover + brackets/clips", "likely", "Cover and side brackets usually go together")
        add("Rear reinforcer / crash bar", "possible", "Check for bend behind the cover")
        add("Boot floor / rear panel", "check", "Rear panel creases hide under trim and spare wheel")
        add("Rear lamp mounting tabs", "possible", "Hidden rear mounts crack")
        add("Parking sensors / rear camera & loom", "check", "Sensors and camera sit in the impact zone")
        add("Exhaust rear section / hangers", "check", "Rear hits push the exhaust forward on its rubbers")
        add("Boot seal & latch alignment", "check", "Water leaks follow rear panel movement")
    if corner and rear:
        add(f"{s_name} rear quarter panel", "possible", "Corner load creases the quarter around the lamp and arch")
        add(f"{s_name} rear lamp unit", "possible", "Direct corner load")
        add("Fuel filler / EV charge flap area (if that side)", "check", "Check flap shut lines and inner neck")
    if side:
        add(f"{s_name} door skin / door shell", "likely", "Side load dents skin and can bend the intrusion beam")
        add("Door hinges, check strap & latch", "check", "Doors drop or bind after side hits")
        add("Sill / rocker panel", "possible", "Check inner sill and jacking point, not just the outer skin")
        add("B-pillar / A-pillar alignment", "check", "Pillar movement changes door gaps top to bottom")
        add("Mirror, handle, window regulator & door loom", "possible", "Fitted parts in the door take the shock")
        add("Side airbag / curtain & seatbelt pretensioner", "check", "Side impacts can fire or damage SRS parts — scan it")
        add("Wheel-arch liner & side trim clips", "likely", "Trim clips are one-use in practice")
    if area == "roof":
        add("Roof skin & roof rails", "likely", "Direct load path")
        add("Windscreen / rear screen bonding", "check", "Glass can be stressed without visible cracks")
        add("Pillars (A/B/C) & cant rails", "check", "Measure before assuming cosmetic")
        add("Curtain airbags & headlining", "possible", "Check SRS deployment and trim damage")
        add("Sunroof frame / drains (if fitted)", "check", "Frames distort and leak")
    if area == "under":
        add("Undertray / sump guard", "likely", "First contact underneath")
        add("Suspension arms, subframe & mounts", "possible", "Kerb strikes bend arms and shift subframes")
        add("Steering rack / track rods", "check", "Check toe and rack gaiters")
        add("Exhaust, fuel/brake lines & floor pan", "check", "Inspect full length on a ramp")
        add("Wheel bearing & hub", "possible", "Impact noise often appears later")
    if severity == "light":
        for p in parts.values():
            if p["level"] == "likely" and not re.search(r"clips|brackets|cover|trim|undertray", p["part"], re.I):
                p["level"] = "possible"
    if severity in ("heavy", "severe"):
        add("Inner structural panel / chassis leg end", "possible", "Heavy load travels past bolt-on parts into the structure")
        add("Panel alignment / jig & measuring check", "likely", "Gaps and shut lines need measuring, not eyeballing")
        warnings.append("Heavy hit: do not order final parts until stripped and measured — hidden structural damage changes the estimate.")
        steps.append("Strip and photograph hidden damage before ordering; send supplementary estimate if structure is involved.")
    if severity == "severe":
        add("SRS components (airbags, pretensioners, control unit)", "possible", "Severe impacts commonly fire or lock SRS parts")
        warnings.append("Severe damage: check manufacturer repair method, high-voltage isolation on EV/hybrid, and whether the vehicle is repairable at all before stripping further.")
    if "bumper" in signs:
        add("Bumper brackets, clips & fixings", "likely", "Displaced bumpers have usually broken their mounts")
    if "lamp" in signs:
        add("Lamp unit (complete)", "likely", "Cracked/misaligned lamps rarely reseal or re-aim")
        add("Lamp wiring connector & adjuster motors", "check", "Connectors crack and motors stall after impact")
        steps.append("Headlamp aim check after repair.")
    if signs & {"gaps", "shut"}:
        add("Hinges, latch & striker adjustment/replacement", "possible", "Shut-line problems point to hinge or aperture movement")
        add("Inner aperture / pillar alignment check", "likely", "Uneven gaps mean something behind has moved")
        steps.append("Measure apertures and compare side-to-side before paint.")
    if signs & {"wheel", "steering", "ride"}:
        add("Suspension arm(s), hub & wheel bearing", "possible", "Wheel load bends arms and damages bearings")
        add("Track rod end / steering rack gaiter", "check", "Bent track rods hide behind gaiters")
        add("Wheel alignment (4-wheel) + tyre inspection", "likely", "Any wheel/steering symptom needs geometry checked")
        warnings.append("Steering/suspension symptoms: do not road-test at speed until inspected on a ramp.")
        steps.append("Book 4-wheel alignment after suspension work; check tyre sidewall inside and out.")
    if "leak" in signs:
        add("Radiator / condenser / intercooler (as fitted)", "possible", "Leaks after a hit usually mean a cracked core or end tank")
        add("Coolant hoses, clips & washer bottle/pump", "check", "Trace the leak — washer fluid is often mistaken for coolant")
        warnings.append("Fluid leak: identify it before running the engine; coolant loss overheats fast.")
    if "airbag" in signs:
        add("Airbag(s), pretensioners & SRS control unit", "likely", "Deployed SRS parts are single-use; units often need replacing/resetting per manufacturer method")
        add("Crash sensors & SRS wiring", "check", "Sensors in the impact zone may be damaged")
        warnings.append("SRS deployed/lit: follow manufacturer method exactly; scan with suitable diagnostic kit before and after.")
        steps.append("Diagnostic scan (pre- and post-repair) and record fault codes.")
    if "adas" in signs:
        add("ADAS sensor / radar / camera + bracket", "possible", "Brackets bend millimetres and throw calibration out")
        add("Sensor wiring & connectors", "check", "Pinched looms cause intermittent faults")
        steps.append("ADAS recalibration after repair (static/dynamic as manufacturer specifies) — book it before handover.")
    if "glass" in signs:
        add("Glass + bonding kit / seals", "likely", "Cracked glass is replaced, not repaired, in structural apertures")
        add("Window regulator, channels & door membrane", "check", "Glass runs get bent in side hits")
        steps.append("If a camera sits behind the windscreen, it will need recalibration after glass replacement.")
    if front:
        steps.append("Check cooling fan operation and air-con performance before handover.")
    if rear:
        steps.append("Water-test boot/rear lamps after repair; check spare wheel well for creasing.")
    steps.append("Road test, wash, and final quality check against the estimate before marking Ready to collect.")

    ordered = sorted(parts.values(), key=lambda p: (-LEVEL_RANK[p["level"]], p["part"]))
    return {
        "area_label": dict(AREAS).get(area, area),
        "parts": ordered,
        "warnings": warnings,
        "next_steps": list(dict.fromkeys(steps)),
    }
