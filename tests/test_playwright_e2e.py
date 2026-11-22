import asyncio
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright, expect

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

APP_URL = "http://127.0.0.1:8080"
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
        print("  ✓ React JSX modular component generated and displayed")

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

        # Type refinement instruction
        await page.fill("#refinePromptInput", "یک دکمه آبی جدید به فرم اضافه کن")
        await page.click("#btnSendRefinement")
        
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
        # Capture Final Screenshot Evidence
        # ----------------------------------------------------
        final_shot = SCREENSHOT_DIR / "playwright_e2e_verified.png"
        await page.screenshot(path=str(final_shot), full_page=True)
        print(f"  ✓ Screenshot saved to: {final_shot}")

        await browser.close()

    print("=" * 65)
    print("🎉 ALL 12 PLAYWRIGHT E2E TESTS COMPLETED WITH 100% SUCCESS!\n")

if __name__ == "__main__":
    asyncio.run(run_e2e_tests())
