"""Progressive Web App support: manifest, service worker, offline page, icons.

Icons are generated with the standard library only, so the repository needs
no binary image files. Live workshop data always comes from the network;
the service worker only provides an offline fallback page.
"""

import json
import struct
import zlib

from django.http import HttpResponse
from django.views.decorators.http import require_GET

THEME_COLOUR = "#10233f"
BACKGROUND_COLOUR = "#f4f7fb"


@require_GET
def manifest(request):
    data = {
        "name": "MJBodyshop",
        "short_name": "MJBodyshop",
        "description": "Accident repair job organiser for the workshop.",
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "theme_color": THEME_COLOUR,
        "background_color": BACKGROUND_COLOUR,
        "icons": [
            {
                "src": "/pwa-icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "/pwa-icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
        ],
    }
    return HttpResponse(
        json.dumps(data), content_type="application/manifest+json"
    )


SERVICE_WORKER_JS = """\
const CACHE = "mjbodyshop-pwa-v1";
const SHELL = ["/offline/", "/manifest.webmanifest", "/pwa-icon-192.png", "/pwa-icon-512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (request.mode === "navigate") {
    // Network-first: live job data must never be served stale from cache.
    event.respondWith(
      fetch(request).catch(() => caches.match("/offline/"))
    );
    return;
  }

  if (SHELL.includes(url.pathname)) {
    event.respondWith(
      caches.match(request).then((cached) => cached || fetch(request))
    );
  }
});
"""


@require_GET
def service_worker(request):
    response = HttpResponse(
        SERVICE_WORKER_JS, content_type="application/javascript"
    )
    # Served from the site root, so its scope is the whole app.
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response


OFFLINE_HTML = """\
<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#10233f">
<title>MJBodyshop — offline</title>
<style>
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",sans-serif;
         background:#f4f7fb; color:#17202a; display:grid; place-items:center;
         min-height:100vh; padding:1.5rem; box-sizing:border-box; }
  main { background:white; border:1px solid #dbe3ec; border-radius:1rem;
         padding:2rem; max-width:26rem; text-align:center; }
  h1 { margin-top:0; }
  button { border:0; border-radius:.55rem; padding:.7rem 1.2rem;
           background:#1457d9; color:white; font:inherit; font-weight:650; }
</style>
</head>
<body>
<main>
  <h1>You are offline</h1>
  <p>MJBodyshop needs an internet connection for live job information.
     Check your connection, then try again.</p>
  <button onclick="location.reload()">Try again</button>
</main>
</body>
</html>
"""


@require_GET
def offline(request):
    return HttpResponse(OFFLINE_HTML, content_type="text/html; charset=utf-8")


# 5x7 bitmap glyphs for the icon letters.
_GLYPHS = {
    "M": [
        "10001",
        "11011",
        "10101",
        "10101",
        "10001",
        "10001",
        "10001",
    ],
    "J": [
        "00111",
        "00001",
        "00001",
        "00001",
        "00001",
        "10001",
        "01110",
    ],
}


def _png_chunk(tag, payload):
    chunk = struct.pack(">I", len(payload)) + tag + payload
    chunk += struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
    return chunk


def _icon_png(size):
    """Draw a simple MJ monogram on the brand colour as a PNG."""
    background = (0x10, 0x23, 0x3F)
    accent = (0x14, 0x57, 0xD9)
    foreground = (0xFF, 0xFF, 0xFF)

    letters = "MJ"
    glyph_w, glyph_h = 5, 7
    total_units_w = len(letters) * glyph_w + (len(letters) - 1)
    # Keep the monogram inside the maskable safe zone (central 80%).
    scale = max(1, int(size * 0.62 / total_units_w))
    draw_w = total_units_w * scale
    draw_h = glyph_h * scale
    origin_x = (size - draw_w) // 2
    origin_y = (size - draw_h) // 2
    bar_h = max(2, size // 24)

    rows = []
    for y in range(size):
        row = bytearray()
        row.append(0)  # PNG filter type: none
        for x in range(size):
            pixel = background
            if y >= size - bar_h:
                pixel = accent
            gx = (x - origin_x) // scale if origin_x <= x < origin_x + draw_w else -1
            gy = (y - origin_y) // scale if origin_y <= y < origin_y + draw_h else -1
            if gx >= 0 and gy >= 0:
                letter_index, col = divmod(gx, glyph_w + 1)
                if col < glyph_w and _GLYPHS[letters[letter_index]][gy][col] == "1":
                    pixel = foreground
            row.extend(pixel)
        rows.append(bytes(row))

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(b"".join(rows)))
        + _png_chunk(b"IEND", b"")
    )


@require_GET
def icon_192(request):
    return HttpResponse(_icon_png(192), content_type="image/png")


@require_GET
def icon_512(request):
    return HttpResponse(_icon_png(512), content_type="image/png")
