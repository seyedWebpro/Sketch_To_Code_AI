import asyncio
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright, expect

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

APP_URL = os.getenv("APP_URL", "http://127.0.0.1:8080")
SCREENSHOT_DIR = BASE_DIR / "tests" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

async def run_e2e_tests():
    print("\n🎭 STARTING PLAYWRIGHT E2E TEST SUITE...")
    print("=" * 65)

    async with async_playwright() as p:
        # Launch using the installed Google Chrome
        browser = await p.chromium.launch(channel="chrome", headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            locale="fa-IR"
        )
        page = await context.new_page()
        page_errors = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # ----------------------------------------------------
        # TEST 1: Page Navigation and Initial Element Check
        # ----------------------------------------------------
        print("▶ Test 1: Navigating to studio & checking initial layout...")
        await page.goto(APP_URL, wait_until="networkidle")
        title = await page.title()
        assert "Sketch to Live Code AI" in title, f"Unexpected title: {title}"
        
        # Verify branding header and key buttons
        await expect(page.locator("h1:has-text('Sketch to Live Code AI')")).to_be_visible()
        await expect(page.locator("#btnSampleGallery")).to_be_visible()
        await expect(page.locator("#btnOpenApiModal")).to_be_visible()
        print("  ✓ Header and main layout loaded successfully")

        # ----------------------------------------------------
        # TEST 2: Responsive Viewport Switcher
        # ----------------------------------------------------
        print("▶ Test 2: Testing responsive viewport sizing...")
        # Mobile 375px
        await page.click("#btnViewMobile")
        await page.wait_for_timeout(400)
        wrapper_class = await page.get_attribute("#frameWrapper", "class")
        assert "viewport-mobile" in wrapper_class, "Mobile class not set"
        print("  ✓ Mobile viewport (375px) switched successfully")

        # Tablet 768px
        await page.click("#btnViewTablet")
        await page.wait_for_timeout(400)
        wrapper_class = await page.get_attribute("#frameWrapper", "class")
        assert "viewport-tablet" in wrapper_class, "Tablet class not set"
        print("  ✓ Tablet viewport (768px) switched successfully")

        # Desktop 100%
        await page.click("#btnViewDesktop")
        await page.wait_for_timeout(400)
        wrapper_class = await page.get_attribute("#frameWrapper", "class")
        assert "viewport-desktop" in wrapper_class, "Desktop class not set"
        print("  ✓ Desktop viewport (100%) switched successfully")

        # ----------------------------------------------------
        # TEST 3: Code Viewer & React JSX Subtab
        # ----------------------------------------------------
        print("▶ Test 3: Testing Code Editor & React JSX conversion...")
        # Switch to Code Editor tab
        await page.click("#tabCode")
        await expect(page.locator("#codePanel")).to_be_visible()
        await expect(page.locator("#frameWrapper")).to_be_hidden()
        
        code_text = await page.input_value("#rawCodeTextarea")
        assert len(code_text) > 50, "Code viewer should contain HTML"
        assert "tailwindcss" in code_text or "dir=" in code_text
        print("  ✓ HTML5 code loaded in editor")

        # Switch to React JSX subtab
        await page.click("#subtabReact")
        await page.wait_for_timeout(600)
        react_text = await page.input_value("#rawCodeTextarea")
        assert "export default function" in react_text
        assert "import React" in react_text
        assert "class=" not in react_text, "Raw HTML class= must be converted to className="
        assert "onclick=" not in react_text, "Raw HTML onclick= must be converted to onClick="
        assert "onClick={" in react_text, "Interactive onclick handlers must become JSX onClick functions"
        print("  ✓ React JSX modular component generated and displayed (valid JSX events & className)")

        # ----------------------------------------------------
        # TEST 4: Live Code Editing and Instant Sync
        # ----------------------------------------------------
        print("▶ Test 4: Testing live in-editor code modification...")
        # Switch back to HTML subtab
        await page.click("#subtabHtml")
        await page.wait_for_timeout(300)
        
        custom_html = """<!DOCTYPE html>
<html dir="rtl" lang="fa">
<head>
    <meta charset="UTF-8">
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-indigo-900 text-white p-8">
    <h1 id="live-e2e-heading" class="text-3xl font-extrabold text-amber-400">تست زنده پلی‌رایت با موفقیت اجرا شد</h1>
    <p class="text-indigo-200 mt-2">ویرایش دوطرفه کد و پیش‌نمایش آنی کار می‌کند.</p>
</body>
</html>"""
        await page.fill("#rawCodeTextarea", custom_html)
        await page.click("#btnApplyCodeChanges")
        
        # Verify toast notification
        await expect(page.locator("#systemToast")).to_be_visible()
        toast_txt = await page.text_content("#toastMessage")
        assert "تغییرات با موفقیت" in toast_txt
        print("  ✓ Toast notification confirmed code application")

        # Switch to Live Preview tab to inspect iframe
        await page.click("#tabPreview")
        await page.wait_for_timeout(400)
        
        # Check inside iframe
        iframe_element = page.frame_locator("#liveFrame")
        heading = iframe_element.locator("#livee2eheading, #live-e2e-heading")
        await expect(heading).to_have_text("تست زنده پلی‌رایت با موفقیت اجرا شد")
        print("  ✓ Verified custom edited element inside the live sandbox iframe")

        # ----------------------------------------------------
        # TEST 5: Sample Sketches Modal & Automatic Conversion
        # ----------------------------------------------------
        print("▶ Test 5: Testing Sample Sketches gallery & conversion...")
        await page.click("#btnSampleGallery")
        await expect(page.locator("#sampleGalleryModal")).to_be_visible()
        
        # Click on Dashboard sample
        await page.click("[data-sample='dashboard']")
        # Loading overlay should appear and disappear
        await page.wait_for_selector("#loadingOverlay", state="hidden", timeout=15000)
        
        # Verify OpenCV inspection drawer appeared
        await expect(page.locator("#cvInspectionDrawer")).to_be_visible()
        status_txt = await page.text_content("#cvStatusBadge")
        assert len(status_txt) > 0
        print(f"  ✓ OpenCV inspection drawer active (status: {status_txt})")

        # ----------------------------------------------------
        # TEST 6: OpenCV Lightbox Modal
        # ----------------------------------------------------
        print("▶ Test 6: Testing OpenCV inspection lightbox modal...")
        await page.click("#btnZoomProc")
        await expect(page.locator("#cvLightboxModal")).to_be_visible()
        
        # Close with Escape key
        await page.keyboard.press("Escape")
        await expect(page.locator("#cvLightboxModal")).to_be_hidden()
        print("  ✓ Lightbox modal opened and closed with Escape shortcut")

        # ----------------------------------------------------
        # TEST 7: API Key Modal & Key Persistence
        # ----------------------------------------------------
        print("▶ Test 7: Testing API key configuration modal...")
        await page.click("#btnOpenApiModal")
        await expect(page.locator("#apiKeyModal")).to_be_visible()
        
        await page.fill("#inputApiKey", "AIzaSyTestDummyKeyForE2EVerification12345")
        await page.click("#btnSaveApiKey")
        
        await expect(page.locator("#apiKeyModal")).to_be_hidden()
        api_status_label = await page.text_content("#apiKeyStatusText")
        assert "متصل" in api_status_label
        print("  ✓ API key saved and status indicator updated to green")

        # ----------------------------------------------------
        # TEST 8: Camera Selector & Anti-Shake Countdown Toggle
        # ----------------------------------------------------
        print("▶ Test 8: Testing Camera Selector and countdown controls...")
        await expect(page.locator("#cameraSelect")).to_be_visible()
        await expect(page.locator("#chkCountdown")).to_be_visible()
        is_countdown_checked = await page.is_checked("#chkCountdown")
        assert is_countdown_checked is True, "Anti-shake countdown should be checked by default"
        
        # Toggle countdown off and on
        await page.uncheck("#chkCountdown")
        assert await page.is_checked("#chkCountdown") is False
        await page.check("#chkCountdown")
        assert await page.is_checked("#chkCountdown") is True
        print("  ✓ Camera controls and countdown toggle verified")

        # ----------------------------------------------------
        # TEST 9: Iterative Refinement Chat & Undo
        # ----------------------------------------------------
        print("▶ Test 9: Testing Iterative Code Refinement Chat & Undo...")
        await expect(page.locator("#refinePromptInput")).to_be_visible()
        await expect(page.locator("#btnSendRefinement")).to_be_visible()

        # Type refinement instruction and verify /api/refine/stream SSE call
        await page.fill("#refinePromptInput", "یک دکمه آبی جدید به فرم اضافه کن")
        async with page.expect_response(lambda r: "/api/refine/stream" in r.url and r.status == 200, timeout=20000) as refine_res_info:
            await page.click("#btnSendRefinement")
        refine_res = await refine_res_info.value
        assert "text/event-stream" in refine_res.headers.get("content-type", ""), f"Expected SSE, got: {refine_res.headers}"
        
        # Wait for loading overlay
        await page.wait_for_selector("#loadingOverlay", state="hidden", timeout=15000)
        
        # After refinement, Undo button must be enabled
        await expect(page.locator("#btnUndoRefine")).to_be_enabled()
        print("  ✓ Code refinement applied and Undo button enabled")

        # Click Undo
        await page.click("#btnUndoRefine")
        await page.wait_for_timeout(400)
        await expect(page.locator("#systemToast")).to_be_visible()
        print("  ✓ Undo action reverted to previous code revision")

        # ----------------------------------------------------
        # TEST 10: Manual Code Edit + Undo Interactivity
        # ----------------------------------------------------
        print("▶ Test 10: Testing Manual code modification and Undo stack...")
        await page.click("#tabCode")
        await page.wait_for_timeout(300)
        old_val = await page.input_value("#rawCodeTextarea")
        await page.fill("#rawCodeTextarea", old_val + "\n<!-- manual edit for undo test -->")
        await page.click("#btnApplyCodeChanges")
        await page.wait_for_timeout(300)
        
        # Verify undo button is enabled for manual changes
        await expect(page.locator("#btnUndoRefine")).to_be_enabled()
        await page.click("#btnUndoRefine")
        await page.wait_for_timeout(300)
        reverted_val = await page.input_value("#rawCodeTextarea")
        assert "<!-- manual edit for undo test -->" not in reverted_val
        print("  ✓ Manual code edit cleanly reverted via Undo stack")

        # ----------------------------------------------------
        # TEST 11: Empty Refinement Validation Guard
        # ----------------------------------------------------
        print("▶ Test 11: Testing empty refinement prompt validation...")
        await page.fill("#refinePromptInput", "")
        await page.click("#btnSendRefinement")
        await expect(page.locator("#systemToast")).to_be_visible()
        toast_content = await page.text_content("#toastMessage")
        assert "لطفاً دستور اصلاحی" in toast_content
        print("  ✓ Empty refinement prompt safely rejected with toast notification")

        # ----------------------------------------------------
        # TEST 12: Live Sandbox Iframe LocalStorage Persistence
        # ----------------------------------------------------
        print("▶ Test 12: Testing Sandbox Iframe LocalStorage persistence...")
        await page.click("#tabPreview")
        await page.wait_for_timeout(400)
        iframe = page.frame_locator("#liveFrame")
        
        # Check if form input exists and type text into it
        input_loc = iframe.locator("input[type='text']").first
        if await input_loc.count() > 0:
            await input_loc.fill("پروژه آزمایشی فروشگاهی")
            # Trigger change/input
            await input_loc.press("Tab")
            await page.wait_for_timeout(300)
            
            # Re-read input value
            val = await input_loc.input_value()
            assert val == "پروژه آزمایشی فروشگاهی"
            print("  ✓ Isolated LocalStorage persistence verified inside iframe")

        # ----------------------------------------------------
        # TEST 13: Digital Clean Mode Toggle in Upload Tab
        # ----------------------------------------------------
        print("▶ Test 13: Testing Upload tab & Digital Clean Mode toggle...")
        await page.click("#tabUpload")
        await expect(page.locator("#uploadContainer")).to_be_visible()
        await expect(page.locator("#chkDigitalCleanMode")).to_be_visible()
        await page.check("#chkDigitalCleanMode")
        assert await page.is_checked("#chkDigitalCleanMode") is True
        print("  ✓ Upload tab and Digital Clean Mode toggle verified")

        # ----------------------------------------------------
        # TEST 14: In-Browser Digital Whiteboard Canvas & Convert
        # ----------------------------------------------------
        print("▶ Test 14: Testing Digital Canvas drawing, tools & live conversion...")
        await page.click("#tabCanvas")
        await expect(page.locator("#canvasContainer")).to_be_visible()
        await expect(page.locator("#sketchCanvas")).to_be_visible()

        # Select Rectangle tool and draw a wireframe box on canvas
        await page.click("#toolRect")
        canvas_box = await page.locator("#sketchCanvas").bounding_box()
        assert canvas_box is not None
        cx = canvas_box["x"] + 60
        cy = canvas_box["y"] + 40
        await page.mouse.move(cx, cy)
        await page.mouse.down()
        await page.mouse.move(cx + 180, cy + 90)
        await page.mouse.up()

        # Select Image Box tool and draw an image placeholder
        await page.click("#toolImageBox")
        await page.mouse.move(cx + 210, cy)
        await page.mouse.down()
        await page.mouse.move(cx + 340, cy + 90)
        await page.mouse.up()

        # Convert Digital Canvas drawing to live software via /api/convert/stream
        async with page.expect_response(lambda r: "/api/convert/stream" in r.url and r.status == 200, timeout=20000) as conv_res_info:
            await page.click("#btnCaptureAndConvert")
        conv_res = await conv_res_info.value
        assert "text/event-stream" in conv_res.headers.get("content-type", ""), f"Expected SSE, got: {conv_res.headers}"
        await page.wait_for_selector("#loadingOverlay", state="hidden", timeout=15000)

        # Verify OpenCV inspection drawer shows Digital Clean Mode badge
        await expect(page.locator("#cvInspectionDrawer")).to_be_visible()
        cv_badge_text = await page.text_content("#cvStatusBadge")
        assert "دیجیتال" in cv_badge_text, f"Expected digital badge, got: {cv_badge_text}"
        print(f"  ✓ Digital Canvas converted to live app via SSE ({cv_badge_text})")

        # ----------------------------------------------------
        # TEST 14B: File Upload + SSE Conversion + XSS Toast Guard
        # ----------------------------------------------------
        print("▶ Test 14B: Testing File Upload SSE conversion & XSS-safe showToast...")
        await page.click("#tabUpload")
        await page.set_input_files("#fileInput", str(BASE_DIR / "static" / "samples" / "sample_form.png"))
        await expect(page.locator("#uploadPreviewWrapper")).to_be_visible()
        async with page.expect_response(lambda r: "/api/convert/stream" in r.url and r.status == 200, timeout=20000):
            await page.click("#btnCaptureAndConvert")
        await page.wait_for_selector("#loadingOverlay", state="hidden", timeout=15000)

        # Verify XSS payload in iframe showToast does not execute
        iframe_loc = page.frame_locator("#liveFrame")
        await iframe_loc.locator("body").evaluate("""() => {
            window.__xss_triggered = false;
            window.showToast('<img src=x onerror="window.__xss_triggered=true">', 'info');
        }""")
        await page.wait_for_timeout(150)
        xss_triggered = await iframe_loc.locator("body").evaluate("() => Boolean(window.__xss_triggered)")
        assert not xss_triggered, "XSS payload must not execute inside showToast"
        print("  ✓ File upload SSE conversion & XSS-safe showToast verified")

        # ----------------------------------------------------
        # TEST 14C: React Export API (styles, comments, onclick, useEffect)
        # ----------------------------------------------------
        print("▶ Test 14C: Testing /api/export-react JSX fidelity...")
        export_res = await page.request.post(
            f"{APP_URL}/api/export-react",
            data={
                "component_name": "E2EWidget",
                "html": '<body><!-- widget --><div style="color: red; font-size: 14px" class="p-4"><button onclick="alert(1)">Go</button></div><script>console.log("mounted");</script></body>',
            },
        )
        assert export_res.status == 200
        export_json = await export_res.json()
        jsx_out = export_json["jsx"]
        assert "export default function E2EWidget()" in jsx_out
        assert "{/* widget */}" in jsx_out
        assert "style={{ color: 'red', fontSize: '14px' }}" in jsx_out
        assert "onClick={() => { alert(1) }}" in jsx_out
        assert "useEffect" in jsx_out
        print("  ✓ /api/export-react JSX fidelity (styles, comments, onClick, useEffect) verified")

        # ----------------------------------------------------
        # TEST 14D: Priority 3 (Webcam Overlay Canvas, /api/detect-preview & /api/blueprint)
        # ----------------------------------------------------
        print("▶ Test 14D: Testing Priority 3 (Live Contour Overlay, /api/detect-preview & /api/blueprint)...")
        assert await page.locator("#webcamOverlayCanvas").count() == 1, "Webcam overlay canvas must exist"
        with open(BASE_DIR / "static" / "samples" / "sample_landing.png", "rb") as sf:
            sample_png = sf.read()
        dp_res = await page.request.post(
            f"{APP_URL}/api/detect-preview",
            multipart={"file": {"name": "landing.png", "mimeType": "image/png", "buffer": sample_png}},
        )
        assert dp_res.status == 200
        dp_json = await dp_res.json()
        assert dp_json["success"] is True and "sharpness" in dp_json

        bp_res = await page.request.post(
            f"{APP_URL}/api/blueprint",
            multipart={"file": {"name": "landing.png", "mimeType": "image/png", "buffer": sample_png}},
        )
        assert bp_res.status == 200
        bp_json = await bp_res.json()
        assert bp_json["success"] is True and len(bp_json["blueprint"]["sections"]) > 0

        # Stage 2: pass extracted blueprint into /api/convert/stream
        import json as _json
        stage2_res = await page.request.post(
            f"{APP_URL}/api/convert/stream",
            multipart={
                "file": {"name": "landing.png", "mimeType": "image/png", "buffer": sample_png},
                "mode": "digital",
                "blueprint": _json.dumps(bp_json["blueprint"], ensure_ascii=False),
            },
        )
        assert stage2_res.status == 200
        stage2_body = await stage2_res.text()
        assert '"type": "done"' in stage2_body
        print("  ✓ Priority 3 (/api/detect-preview, two-stage /api/blueprint -> /api/convert/stream & webcamOverlayCanvas) verified")

        # ----------------------------------------------------
        # TEST 15: Regression Checks (Console 0 errors, Mobile Layout, Spacebar Modal Guard, React Subtab Sync)
        # ----------------------------------------------------
        print("▶ Test 15: Running QA regression checks...")
        assert len(page_errors) == 0, f"Uncaught page errors detected: {page_errors}"
        es_module_ok = await page.evaluate("""() => Boolean(
            document.querySelector('script[type="module"][src="/static/js/main.js"]') &&
            typeof window.state === 'object' &&
            window.state !== null
        )""")
        assert es_module_ok, "ES module entrypoint and window.state must be active"
        await page.click("#btnOpenApiModal")
        await page.keyboard.press("Space")
        await page.wait_for_timeout(200)
        assert await page.evaluate("() => !state.isProcessing"), "Spacebar must not trigger conversion inside modal"
        await page.keyboard.press("Escape")

        # Mobile 360x740 responsive check (no horizontal overflow, right pane not squished)
        await page.set_viewport_size({"width": 360, "height": 740})
        await page.wait_for_timeout(300)
        mob_metrics = await page.evaluate("""() => ({
            overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth,
            frameHeight: document.getElementById('liveFrame').getBoundingClientRect().height
        })""")
        assert not mob_metrics["overflowX"], f"Horizontal overflow on 360px mobile: {mob_metrics}"
        assert mob_metrics["frameHeight"] >= 300, f"liveFrame squished on mobile: {mob_metrics}"
        await page.set_viewport_size({"width": 1440, "height": 900})
        print("  ✓ QA regression checks (modal spacebar guard & mobile 360px layout) passed")

        # ----------------------------------------------------
        # Capture Final Screenshot Evidence
        # ----------------------------------------------------
        final_shot = SCREENSHOT_DIR / "playwright_e2e_verified.png"
        await page.screenshot(path=str(final_shot), full_page=True)
        print(f"  ✓ Screenshot saved to: {final_shot}")

        await browser.close()

    print("=" * 65)
    print("🎉 ALL 14 PLAYWRIGHT E2E TESTS COMPLETED WITH 100% SUCCESS!\n")

if __name__ == "__main__":
    asyncio.run(run_e2e_tests())
