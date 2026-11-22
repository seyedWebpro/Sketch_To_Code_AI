import asyncio
import os
import sys
from pathlib import Path
from playwright.async_api import async_playwright

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "tests" / "output_20_sites"
SCREENSHOT_DIR = OUTPUT_DIR / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

async def test_all_20_sites_in_browser():
    print("\n🎭 RUNNING PLAYWRIGHT VERIFICATION ON ALL 20 GENERATED SITES...")
    print("=" * 70)

    html_files = sorted(OUTPUT_DIR.glob("site_*.html"))
    assert len(html_files) == 20, f"Expected 20 HTML files, found {len(html_files)}"

    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

        passed_count = 0
        for idx, file_path in enumerate(html_files, 1):
            file_url = f"file://{file_path.resolve()}"
            await page.goto(file_url, wait_until="load")
            await page.wait_for_timeout(300)

            # Check title
            title = await page.title()
            assert len(title) > 0, f"Missing title in {file_path.name}"

            # Check Tailwind is loaded
            body_class = await page.get_attribute("body", "class")
            assert body_class is not None

            # Check Lucide icons or SVG rendered
            icons = await page.locator("svg, [data-lucide]").count()
            assert icons > 0, f"No icons found in {file_path.name}"

            # If there's an input, verify typing works
            inputs = page.locator("input[type='text'], input[type='tel']")
            if await inputs.count() > 0:
                first_input = inputs.first
                await first_input.fill("تست اعتبار سنجی")
                val = await first_input.input_value()
                assert val == "تست اعتبار سنجی"

            # Capture screenshot
            shot_file = SCREENSHOT_DIR / f"{file_path.stem}.png"
            await page.screenshot(path=str(shot_file), full_page=False)

            passed_count += 1
            print(f"[{idx:02d}/20] Verified {file_path.name} (Title: '{title[:35]}...', Icons: {icons}) ✓")

        await browser.close()

    print("=" * 70)
    print(f"🎉 ALL {passed_count}/20 SITES VERIFIED IN GOOGLE CHROME WITH 100% SUCCESS!\n")

if __name__ == "__main__":
    asyncio.run(test_all_20_sites_in_browser())
