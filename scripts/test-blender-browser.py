"""Offline software-WebGL smoke test of the exported Christmas village."""
import functools
import http.server
import os
from pathlib import Path
import threading
from datetime import datetime
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
THREE = Path(os.environ["THREE_PACKAGE_DIR"]).resolve()
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{server.server_port}"
cdn = "https://cdn.jsdelivr.net/npm/three@0.160.0/"
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(viewport={"width":1280,"height":900}, timezone_id="Asia/Ho_Chi_Minh", service_workers="block", reduced_motion="reduce", device_scale_factor=1)
        def route_request(route):
            url = route.request.url
            if url.startswith(origin + "/"):
                return route.continue_()
            if url.startswith(cdn):
                relative = urlsplit(url[len(cdn):]).path
                path = (THREE / relative).resolve()
                if path.is_relative_to(THREE) and path.is_file():
                    return route.fulfill(path=str(path), content_type="text/javascript", headers={"Access-Control-Allow-Origin":"*"})
            route.abort()
        context.route("**/*", route_request)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.clock.set_fixed_time(datetime.fromisoformat("2026-12-10T12:00:00+00:00"))
        page.add_init_script("localStorage.setItem('wishGraphicsMode','ultra')")
        page.goto(origin + "/index.html", wait_until="domcontentloaded")
        expect(page.locator("body")).to_have_attribute("data-season","christmas",timeout=30000)
        canvas = page.locator("#treeCanvas")
        expect(canvas).to_have_attribute("data-blender-model","full-scene",timeout=90000)
        canvas.scroll_into_view_if_needed()
        page.locator("#layoutExtras > summary").click(timeout=60000)
        expect(page.locator("#lightBtn")).to_be_visible(timeout=30000)
        page.locator("#lightBtn").click(timeout=60000)
        expect(page.locator("#lightBtn")).to_have_text("✧ Ánh đèn lễ hội", timeout=30000)
        assert not errors, errors
        canvas.scroll_into_view_if_needed(timeout=60000)
        canvas.screenshot(path=str(ROOT / "blender-preview.png"), animations="disabled", timeout=120000)
        assert not errors, errors
        print("PASS: full exported scene loaded and light control works in software WebGL")
        browser.close()
finally:
    server.shutdown()
