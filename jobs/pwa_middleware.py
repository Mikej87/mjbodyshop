"""Inject PWA tags into HTML pages without editing every template."""

HEAD_TAGS = (
    '<link rel="manifest" href="/manifest.webmanifest">'
    '<meta name="theme-color" content="#10233f">'
    '<meta name="mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-status-bar-style" content="default">'
    '<meta name="apple-mobile-web-app-title" content="MJBodyshop">'
    '<link rel="apple-touch-icon" href="/pwa-icon-192.png">'
)

REGISTER_SCRIPT = (
    "<script>"
    'if ("serviceWorker" in navigator) {'
    '  window.addEventListener("load", function () {'
    '    navigator.serviceWorker.register("/service-worker.js", {scope: "/"});'
    "  });"
    "}"
    "</script>"
)


class PWAMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        content_type = response.get("Content-Type", "")
        if (
            getattr(response, "streaming", False)
            or "text/html" not in content_type
        ):
            return response
        charset = getattr(response, "charset", None) or "utf-8"
        try:
            html = response.content.decode(charset)
        except (UnicodeDecodeError, LookupError):
            return response
        if "/manifest.webmanifest" in html or "</head>" not in html:
            return response
        html = html.replace("</head>", HEAD_TAGS + "</head>", 1)
        if "</body>" in html:
            html = html.replace("</body>", REGISTER_SCRIPT + "</body>", 1)
        response.content = html.encode(charset)
        if response.has_header("Content-Length"):
            del response["Content-Length"]
        return response
