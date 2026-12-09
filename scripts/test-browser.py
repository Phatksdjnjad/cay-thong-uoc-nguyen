"""Offline browser smoke tests: never send requests to the live community."""
import functools
import http.server
import pathlib
import struct
import threading
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[1]
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
origin = f"http://127.0.0.1:{server.server_port}"
message = ("Chúc bạn luôn bình an, vui vẻ và gặp nhiều điều tốt đẹp. " * 5)[:240].strip()
cases = [
    ("2026-12-09", "christmas", None),
    ("2026-12-28", "newyear", None),
    ("2026-02-17", "tet", "lunar-1-1"),
    ("2026-07-10", "neutral", None),
    ("2026-09-25", "neutral", "lunar-15-8"),
]
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for day, season, occasion in cases:
            context = browser.new_context(
                viewport={"width": 390, "height": 844},
                is_mobile=True, has_touch=True,
                timezone_id="Asia/Ho_Chi_Minh",
                accept_downloads=True, service_workers="block",
            )
            context.route("**/*", lambda route: route.continue_()
                          if route.request.url.startswith(origin + "/") else route.abort())
            page = context.new_page()
            errors = []
            requests = []
            page.on("request", lambda request: requests.append(request.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.clock.set_fixed_time(datetime.fromisoformat(day + "T05:00:00+00:00"))
            wish = {"id": "wish-test", "sender": "Người bạn thử nghiệm",
                    "recipient": "Bạn bè", "message": message, "symbol": "🎄",
                    "roomId": "cong-dong", "likes": 0,
                    "time": int(datetime.fromisoformat(day + "T05:00:00+00:00").timestamp()*1000),
                    "occasionId": occasion, "occasionYear": 2026 if occasion else None}
            import json
            page.add_init_script("localStorage.setItem('wishGraphicsMode','light');"
                                 "localStorage.setItem('wish-tree-premium-v3',"
                                 + json.dumps(json.dumps([wish], ensure_ascii=False)) + ");"
                                 "window.__cardText=[];"
                                 "const original=CanvasRenderingContext2D.prototype.fillText;"
                                 "CanvasRenderingContext2D.prototype.fillText=function(t,...args){"
                                 "if(this.canvas.width===1200&&this.canvas.height===1500)"
                                 "window.__cardText.push(String(t));return original.call(this,t,...args)};")
            page.goto(origin + "/index.html?utm_source=test&room=cong-dong", wait_until="domcontentloaded")
            expect(page.locator("body")).to_have_attribute("data-season", season)
            expect(page.locator("#tree2D")).to_be_visible(timeout=15000)
            expected_scene = "moon" if occasion == "lunar-15-8" else {
                "christmas": "snow", "newyear": "fireworks",
                "tet": "lanterns", "neutral": "garden",
            }[season]
            expect(page.locator("#tree2D")).to_have_attribute("data-lite-scene", expected_scene)
            expect(page.locator("#tree2D svg")).to_have_count(2)
            expect(page.locator("#tree2D .lite-twinkle")).to_have_count(37)
            expect(page.locator("#tree2D .lite-flake")).to_have_count(24 if expected_scene == "snow" else 0)
            expect(page.locator("#treeCanvas")).to_be_hidden()
            assert not any(".glb" in url.lower() or "three.module.js" in url for url in requests), requests
            page.locator("#tree2D .lite-wish").click()
            expect(page.locator("#viewMessage")).to_have_text(message)
            page.locator('[data-close="viewModal"]').click()
            page.emulate_media(reduced_motion="reduce")
            assert page.locator("#tree2D .lite-sway").evaluate("(e)=>getComputedStyle(e).animationName") == "none"
            page.emulate_media(reduced_motion="no-preference")
            expect(page.locator("#wishCount")).to_have_text("1")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), day
            assert "?utm_" not in page.url and "room=" not in page.url, page.url
            page.locator("#layoutWishes").click()
            expect(page.locator("#listModal")).to_have_class("modal open")
            page.locator("#wishList .wish-item").first.click()
            expect(page.locator("#viewMessage")).to_have_text(message)
            page.locator('[data-close="viewModal"]').click()
            if page.locator("#listModal").evaluate("(e)=>e.classList.contains('open')"):
                page.locator('[data-close="listModal"]').click()
            with page.expect_download(timeout=15000) as download_info:
                page.locator("#layoutCards").click()
            download = download_info.value
            data = download.path().read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n", day
            assert struct.unpack(">II", data[16:24]) == (1200, 1500), day
            drawn = "".join(page.evaluate("window.__cardText"))
            assert "".join(message.split()) in "".join(drawn.split()), (day, "card message truncated")
            page.locator("#roomSelect").select_option("gia-dinh")
            expect(page.locator("#wishCount")).to_have_text("0")
            assert "room=gia-dinh" in page.url
            page.locator("#roomSelect").select_option("cong-dong")
            expect(page.locator("#wishCount")).to_have_text("1")
            page.locator("#addMain").click()
            expect(page.locator("#addModal")).to_have_class("modal open")
            expect(page.locator("#wishForm .privacy-note")).to_be_visible()
            page.locator('#addModal button.close[data-close="addModal"]').click()
            expect(page.locator("#addModal")).not_to_have_class("modal open")
            assert not errors, (day, errors)
            print(f"PASS {day}: {season}, mobile layout, wish list, room switch, PNG export")
            context.close()
        browser.close()
finally:
    server.shutdown()
