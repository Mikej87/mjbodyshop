"""Parsing of scanned QR/barcode text from vehicles and parts labels.

A scan can be almost anything: an MJBodyshop job label, a VIN plate or
door-shut sticker, a parts label, a manufacturer URL, or free text with
labelled fields (``VIN: ...``, ``Colour code: ...``, ``Part no: ...``).
``parse_scan`` pulls out what it can recognise and reports it; the scan
page then lets staff choose what to do. Nothing is ever saved or
overwritten automatically from a scan.
"""

import re

JOB_CODE_RE = re.compile(r"MJBODYSHOP\s*:\s*JOB\s*:\s*(\d+)", re.IGNORECASE)
JOB_URL_RE = re.compile(r"/jobs/(\d+)/?(?:[?#\s]|$)")
URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
# VINs are 17 characters and never use I, O or Q.
VIN_RE = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b")
# UK registrations: current (AB12 CDE), prefix (A123 BCD) and suffix
# (ABC 123D) formats, with or without the space.
REG_RES = [
    re.compile(r"\b[A-Z]{2}\d{2}\s?[A-Z]{3}\b"),
    re.compile(r"\b[A-Z]\d{1,3}\s?[A-Z]{3}\b"),
    re.compile(r"\b[A-Z]{3}\s?\d{1,3}[A-Z]\b"),
]
LABELLED_RES = {
    "vin": re.compile(r"\bVIN\s*[:#]?\s*([A-HJ-NPR-Z0-9]{11,17})\b", re.IGNORECASE),
    "registration": re.compile(
        r"\b(?:REG(?:ISTRATION)?|PLATE)\s*[:#]?\s*([A-Z0-9 ]{5,8})\b", re.IGNORECASE),
    "colour_code": re.compile(
        r"\b(?:COLOU?R|PAINT)\s*(?:CODE)?\s*[:#]\s*([A-Za-z0-9][A-Za-z0-9 ./-]{0,19})",
        re.IGNORECASE),
    "part_number": re.compile(
        r"\b(?:PART\s*(?:NO\.?|NUMBER|#)|P\s*/\s*N|OEM)\s*[:#]?\s*"
        r"([A-Za-z0-9][A-Za-z0-9 ./-]{2,39})", re.IGNORECASE),
}
# A lone token with letters+digits and separators looks like a part number
# (e.g. 5K0-807-217, 8V0807217A, 12345678 is left as generic).
PART_TOKEN_RE = re.compile(r"^[A-Za-z0-9]+(?:[-./ ][A-Za-z0-9]+)+$")


def job_qr_payload(job):
    """Stable text encoded in a job's QR label.

    The first line is the machine-readable job code the scan page opens;
    the rest is human-readable if someone scans it with a generic app.
    """
    vehicle = job.vehicle
    lines = [f"MJBODYSHOP:JOB:{job.pk}", f"Reg: {vehicle.registration}"]
    if vehicle.vin:
        lines.append(f"VIN: {vehicle.vin}")
    description = " ".join(p for p in [vehicle.make, vehicle.model] if p)
    if description:
        lines.append(description)
    return "\n".join(lines)


def _clean(value):
    return re.sub(r"\s+", " ", (value or "").strip()).strip(" .,-/")


def parse_scan(text):
    """Return a dict of recognised fields from scanned/typed text.

    Keys: raw, kind (job/vin/registration/part/url/text), job_id, vin,
    registration, colour_code, part_number, url.
    """
    raw = (text or "").strip()
    result = {
        "raw": raw, "kind": "text", "job_id": None, "vin": "",
        "registration": "", "colour_code": "", "part_number": "", "url": "",
    }
    if not raw:
        return result
    upper = raw.upper()

    match = JOB_CODE_RE.search(raw) or JOB_URL_RE.search(raw)
    if match:
        result["job_id"] = int(match.group(1))
        result["kind"] = "job"

    url = URL_RE.search(raw)
    if url:
        result["url"] = url.group(0).rstrip(").,")
        if result["kind"] == "text":
            result["kind"] = "url"

    labelled = {}
    for field, pattern in LABELLED_RES.items():
        found = pattern.search(raw)
        if found:
            labelled[field] = _clean(found.group(1))

    vin = labelled.get("vin", "").upper().replace(" ", "")
    if len(vin) != 17:
        found = VIN_RE.search(upper.replace("-", ""))
        vin = found.group(0) if found else (vin if len(vin) >= 11 else "")
    result["vin"] = vin

    registration = labelled.get("registration", "").upper().replace(" ", "")
    if not (5 <= len(registration) <= 7 and any(c.isdigit() for c in registration)):
        registration = ""
        # Avoid matching inside a VIN: search a copy with the VIN removed.
        haystack = upper.replace(result["vin"], " ") if result["vin"] else upper
        for pattern in REG_RES:
            found = pattern.search(haystack)
            if found:
                registration = found.group(0).replace(" ", "")
                break
    result["registration"] = registration

    result["colour_code"] = labelled.get("colour_code", "").upper()
    part_number = labelled.get("part_number", "").upper()
    if not part_number and result["kind"] == "text" and "\n" not in raw:
        token = _clean(raw).upper()
        if (PART_TOKEN_RE.match(token) and any(c.isdigit() for c in token)
                and token.replace(" ", "") != result["registration"]
                and len(token) >= 5):
            part_number = token
    result["part_number"] = part_number

    if result["kind"] == "text":
        if result["vin"]:
            result["kind"] = "vin"
        elif result["part_number"]:
            result["kind"] = "part"
        elif result["registration"]:
            result["kind"] = "registration"
    return result
