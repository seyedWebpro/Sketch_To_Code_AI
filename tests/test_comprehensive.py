import asyncio
import os
import sys
import io
import shutil
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from core.camera import (
    process_sketch_pipeline,
    detect_paper_contour,
    order_points,
    four_point_transform,
    remove_shadows_and_enhance,
    compute_image_sharpness
)
from core.code_cleaner import (
    clean_and_enrich_code,
    has_persian_text,
    extract_html_code,
    sanitize_jsx_attributes,
    fix_broken_image_sources,
    convert_to_react_component
)
from core.vision_agent import generate_offline_mock, refine_existing_code, extract_gemini_text_safely, apply_offline_mock_patch
from main import app, cleanup_old_uploads, UPLOADS_DIR
import httpx

# ==========================================
# 1. Computer Vision & OpenCV Edge Case Tests
# ==========================================

def test_cv_rotated_paper():
    """Tests detection and perspective rectification of rotated paper."""
    img = np.zeros((600, 800, 3), dtype=np.uint8) + 40 # dark background desk
    # Draw rotated paper polygon
    pts = np.array([[200, 150], [650, 100], [600, 500], [150, 450]], dtype=np.int32)
    cv2.fillPoly(img, [pts], (245, 245, 245))
    cv2.line(img, (250, 200), (450, 200), (30, 30, 30), 4) # drawing lines
    
    _, enc = cv2.imencode(".jpg", img)
    res = process_sketch_pipeline(enc.tobytes())
    assert res["detected_paper"] is True, "Rotated paper must be detected"
    assert res["processed_shape"]["width"] > 0
    print("✓ CV Test 1: Rotated paper detection and warping passed")

def test_cv_edge_touching_paper():
    """Tests paper touching the edges of the camera frame."""
    img = np.zeros((600, 800, 3), dtype=np.uint8) + 50
    pts = np.array([[0, 0], [799, 0], [799, 599], [0, 599]], dtype=np.int32)
    cv2.fillPoly(img, [pts], (245, 245, 245))
    
    _, enc = cv2.imencode(".jpg", img)
    res = process_sketch_pipeline(enc.tobytes())
    # Should successfully process without crashing
    assert len(res["processed_bytes"]) > 0
    print("✓ CV Test 2: Full-frame paper processing passed")

def test_cv_shadow_removal():
    """Tests shadow elimination across uneven lighting."""
    gray = np.ones((400, 600, 3), dtype=np.uint8) * 230
    for x in range(600):
        gray[:, x] = np.clip(gray[:, x] - int(120 * (1 - x / 600)), 0, 255)
    # Add black marker stroke
    cv2.line(gray, (50, 200), (550, 200), (30, 30, 30), 5)
    
    enhanced = remove_shadows_and_enhance(gray)
    assert enhanced.shape == gray.shape
    # Check that shadow area got lightened
    assert enhanced[100, 50, 0] > gray[100, 50, 0]
    print("✓ CV Test 3: Morphological shadow removal and CLAHE passed")

def test_cv_various_formats():
    """Tests RGBA, Grayscale, and corrupted inputs."""
    # RGBA image
    rgba = np.ones((200, 200, 4), dtype=np.uint8) * 255
    _, enc_rgba = cv2.imencode(".png", rgba)
    res_rgba = process_sketch_pipeline(enc_rgba.tobytes())
    assert len(res_rgba["processed_bytes"]) > 0

    # Corrupted bytes test
    try:
        process_sketch_pipeline(b"bad bytes not an image")
        assert False, "Should raise ValueError for corrupted bytes"
    except ValueError:
        pass
        
    print("✓ CV Test 4: Format flexibility and error resilience passed")

def test_cv_sharpness_detection():
    """Tests Laplacian variance sharpness calculation for blurry vs sharp frames."""
    # Create sharp image with high-contrast text and edges
    sharp_img = np.zeros((300, 300), dtype=np.uint8)
    cv2.putText(sharp_img, "SHARP SKETCH", (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.2, 255, 3)
    sharp_score = compute_image_sharpness(sharp_img)
    
    # Create blurry image by applying strong Gaussian blur
    blurry_img = cv2.GaussianBlur(sharp_img, (31, 31), 10)
    blurry_score = compute_image_sharpness(blurry_img)
    
    assert sharp_score > blurry_score, "Sharp image score must be higher than blurry"
    assert sharp_score > 70.0, "Sharp drawing should exceed 70.0 sharpness threshold"
    assert blurry_score < 70.0, "Blurred drawing should fall below 70.0 sharpness threshold"
    print(f"✓ CV Test 5: Laplacian sharpness detection passed (Sharp: {sharp_score:.1f}, Blurry: {blurry_score:.1f})")

def test_cv_extreme_cases():
    """Tests extreme dimensions, grayscale/BGRA enhance, and degenerate transform points."""
    # 1. Tiny 8x8 image
    tiny = np.ones((8, 8, 3), dtype=np.uint8) * 200
    res_tiny = remove_shadows_and_enhance(tiny)
    assert res_tiny.shape == tiny.shape
    
    # 2. Extreme aspect ratio 1000x15
    strip = np.ones((15, 1000, 3), dtype=np.uint8) * 180
    res_strip = remove_shadows_and_enhance(strip)
    assert res_strip.shape == strip.shape

    # 3. Grayscale input to remove_shadows_and_enhance
    gray = np.ones((100, 100), dtype=np.uint8) * 128
    res_gray = remove_shadows_and_enhance(gray)
    assert res_gray.shape == (100, 100, 3)

    # 4. Degenerate collinear points for perspective transform
    collinear_pts = np.array([[10, 10], [50, 10], [100, 10], [150, 10]], dtype="float32")
    warped_safe = four_point_transform(tiny, collinear_pts)
    assert warped_safe is not None

    print("✓ CV Test 6: Extreme dimensions, grayscale input and degenerate coordinates passed")

# ==========================================
# 2. Code Cleaner, Sanitizer & React Export Tests
# ==========================================

def test_jsx_sanitization():
    """Tests converting LLM-produced JSX attributes into standard HTML5."""
    jsx_input = '<div className="flex items-center" htmlFor="user_id"><img src="#" /></div>'
    sanitized = sanitize_jsx_attributes(jsx_input)
    assert 'class="flex items-center"' in sanitized
    assert 'for="user_id"' in sanitized
    assert 'className=' not in sanitized
    print("✓ Code Cleaner Test 1: JSX attribute sanitization passed")

def test_image_placeholder_replacement():
    """Tests broken image placeholders being replaced with Unsplash photos."""
    code_with_broken_img = '<img src="" alt="Avatar" class="avatar-img"><img src="placeholder.png" alt="Product">'
    fixed = fix_broken_image_sources(code_with_broken_img)
    assert 'images.unsplash.com' in fixed
    assert 'src=""' not in fixed
    assert 'src="placeholder.png"' not in fixed
    print("✓ Code Cleaner Test 2: Image placeholder healing passed")

def test_react_export_generator():
    """Tests modular React JSX functional component export."""
    html_input = '<div class="p-4 bg-white rounded-xl"><h1 class="text-xl">سلام دنیا</h1></div>'
    react_code = convert_to_react_component(html_input, component_name="TestCard")
    assert "export default function TestCard()" in react_code
    assert 'className="p-4 bg-white rounded-xl"' in react_code
    assert "import React" in react_code
    print("✓ Code Cleaner Test 3: React JSX component export passed")

def test_rtl_and_ltr_pipeline():
    """Tests Persian RTL and English LTR font & direction injection."""
    fa_code = clean_and_enrich_code("<div><h1>داشبورد فروش</h1></div>")
    assert 'dir="rtl"' in fa_code
    assert 'Vazirmatn' in fa_code
    assert 'cdn.tailwindcss.com' in fa_code
    assert 'showToast' in fa_code

    en_code = clean_and_enrich_code("<div><h1>Analytics Dashboard</h1></div>")
    assert 'dir="ltr"' in en_code
    assert 'Inter' in en_code
    print("✓ Code Cleaner Test 4: RTL/LTR typography injection passed")

def test_html_markdown_extraction_variations():
    """Tests code extraction from various markdown fences, XML/JSX wrappers, and raw HTML."""
    # 1. Standard ```html fence with doctype
    t1 = "Here is the code:\n```html\n<!DOCTYPE html><html><body><h1>App</h1></body></html>\n```\nEnjoy!"
    assert extract_html_code(t1).startswith("<!DOCTYPE")

    # 2. ```jsx fence with div
    t2 = "```jsx\n<div class='container'><p>Content</p></div>\n```"
    assert extract_html_code(t2) == "<div class='container'><p>Content</p></div>"

    # 3. Raw HTML without fences
    t3 = "<html><head><title>Test</title></head><body>Main</body></html>"
    assert extract_html_code(t3) == t3

    # 4. Partial HTML starting with <main>
    t4 = "```\n<main class='p-4'><button>Click</button></main>\n```"
    assert "<main class='p-4'>" in extract_html_code(t4)
    print("✓ Code Cleaner Test 5: Diverse markdown fence & HTML extraction passed")

def test_persian_mixed_and_diacritics():
    """Tests Persian text detection with mixed English, Persian digits, and Arabic diacritics."""
    assert has_persian_text("داشبورد") is True
    assert has_persian_text("پروژه شماره ۱۲۳۴۵") is True
    assert has_persian_text("سَلامٌ عَلَیکُم") is True # with diacritics
    assert has_persian_text("Dashboard with React Native 123") is False
    assert has_persian_text("صفحه Landing Page") is True
    print("✓ Code Cleaner Test 6: Persian/Arabic typography, digits & diacritics detection passed")

def test_sharpness_uniform_and_boundary_cases():
    """Tests sharpness variance on completely blank/flat image and boundary scores."""
    # 1. Blank white frame (zero edge variation)
    blank = np.ones((200, 200, 3), dtype=np.uint8) * 255
    score_blank = compute_image_sharpness(blank)
    assert score_blank == 0.0, "Uniform image should have 0.0 Laplacian variance"

    # 2. Blank black frame
    black = np.zeros((200, 200, 3), dtype=np.uint8)
    score_black = compute_image_sharpness(black)
    assert score_black == 0.0

    print("✓ CV Test 7: Uniform image and zero-variance boundary cases passed")

def test_localstorage_persistence_engine():
    """Tests isolated LocalStorage persistence script injection in generated code."""
    enriched = clean_and_enrich_code("<div><form><input name='fullname' /><button>ارسال</button></form></div>")
    assert "__app_proto_state_" in enriched, "Must contain isolated localStorage prefix"
    assert "saveFormInputs" in enriched, "Must contain auto-save function"
    assert "restoreFormInputs" in enriched, "Must contain restore function"
    assert "showToast" in enriched, "Must contain user toast notification"
    assert "safeStore" in enriched, "Must contain sandbox safeStore wrapper"
    print("✓ Code Cleaner Test 5: Isolated LocalStorage persistence engine passed")

def test_gemini_safe_response_parser():
    """Tests resilience of response parser with empty, blocked, or valid candidates."""
    # 1. Valid response
    valid_resp = {"candidates": [{"content": {"parts": [{"text": "<h1>Hello</h1>"}]}}]}
    assert extract_gemini_text_safely(valid_resp) == "<h1>Hello</h1>"

    # 2. Blocked by safety filter (no content or parts)
    blocked_resp = {"candidates": [{"finishReason": "SAFETY"}]}
    assert extract_gemini_text_safely(blocked_resp) is None

    # 3. Empty candidates list
    empty_resp = {"candidates": []}
    assert extract_gemini_text_safely(empty_resp) is None

    # 4. Completely malformed json
    assert extract_gemini_text_safely({}) is None
    print("✓ Vision Agent Test 1: Gemini response safety parser resilience passed")

async def test_refine_offline_smart_heuristics():
    """Tests conversational offline smart heuristics for color, theme, and new components."""
    base_html = "<html><body><form><button class='bg-indigo-600'>ثبت</button></form></body></html>"
    
    # 1. Color change to rose/red
    res_red = await refine_existing_code(base_html, "دکمه را قرمز کن")
    assert "rose-600" in res_red["html"]

    # 2. Add input field to form
    res_input = await refine_existing_code(base_html, "یک فیلد به فرم اضافه کن")
    assert "<input" in res_input["html"]

    # 3. Add button to form
    res_btn = await refine_existing_code(base_html, "یک دکمه جدید اضافه کن")
    assert "دکمه افزوده شده" in res_btn["html"]

    # 4. Dark mode theme
    res_dark = await refine_existing_code("<div class='bg-slate-50'>Content</div>", "حالت تاریک")
    assert "bg-slate-950" in res_dark["html"]
    
    print("✓ Vision Agent Test 2: Offline smart patching heuristics passed")

# ==========================================
# 3. FastAPI Endpoints & Integration Tests
# ==========================================

async def test_fastapi_full_endpoints():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # 1. Home page
        res = await client.get("/")
        assert res.status_code == 200
        assert "Sketch to Live Code AI" in res.text

        # 2. Status
        res = await client.get("/api/status")
        assert res.status_code == 200
        assert res.json()["status"] == "online"

        # 3. Default Preview
        res = await client.get("/api/default-preview")
        assert res.status_code == 200
        assert "<!DOCTYPE html>" in res.json()["html"]

        # 4. Export React endpoint
        res = await client.post("/api/export-react", json={"html": "<div class='test'>Content</div>"})
        assert res.status_code == 200
        assert "export default function" in res.json()["jsx"]

        # 5. Iterative Refinement Endpoint (/api/refine)
        sample_html = "<div class='bg-white'><button class='bg-blue-600'>کلیک کنید</button></div>"
        res = await client.post("/api/refine", json={
            "current_html": sample_html,
            "instruction": "رنگ دکمه را سبز کن و متن را به تایید تغییر بده"
        })
        assert res.status_code == 200
        refine_data = res.json()
        assert refine_data["success"] is True
        assert "html" in refine_data
        assert len(refine_data["html"]) > 10

        # Refinement error handling: 400 for empty instruction
        res = await client.post("/api/refine", json={"current_html": sample_html, "instruction": ""})
        assert res.status_code == 400

        # 6. Mock Auth Endpoints
        res = await client.post("/api/auth/login-otp", json={"phone": "09121112233"})
        assert res.status_code == 200
        assert res.json()["success"] is True

        res = await client.post("/api/auth/verify-otp", json={"phone": "09121112233", "otp": "12345"})
        assert res.status_code == 200
        assert "token" in res.json()

        res = await client.get("/api/auth/me")
        assert res.status_code == 200
        assert res.json()["authenticated"] is True

        # 7. All 3 sample sketch endpoints
        for sample in ["landing", "dashboard", "form"]:
            res = await client.get(f"/api/sample/{sample}")
            assert res.status_code == 200
            data = res.json()
            assert data["success"] is True
            assert "html" in data
            assert "processed_image_url" in data

        # 8. Error handling: 404 for unknown sample
        res = await client.get("/api/sample/unknown_xyz")
        assert res.status_code == 404

        # 9. Error handling: 400 for empty API key
        res = await client.post("/api/save-key", json={"api_key": ""})
        assert res.status_code == 400

        # 10. Multipart File Upload Convert
        sample_file = BASE_DIR / "static/samples/sample_landing.png"
        with open(sample_file, "rb") as f:
            files = {"file": ("sketch.png", f.read(), "image/png")}
            res = await client.post("/api/convert", files=files, data={"instruction": "Dark mode"})
            assert res.status_code == 200
            data = res.json()
            assert data["success"] is True
            assert "html" in data
            assert "raw_image_url" in data
            assert "processed_image_url" in data
            assert "sharpness_score" in data

        # 10.5 Digital Clean Mode Multipart Upload Convert
        sample_file = BASE_DIR / "static/samples/sample_landing.png"
        with open(sample_file, "rb") as f:
            files = {"file": ("digital_figma.png", f.read(), "image/png")}
            res = await client.post("/api/convert", files=files, data={"instruction": "Clean SaaS UI", "mode": "digital"})
            assert res.status_code == 200
            data = res.json()
            assert data["success"] is True
            assert data["mode"] == "digital"
            assert data["detected_paper"] is False
            assert data["is_blurry"] is False
            assert "html" in data

        # 11. Error handling: Corrupted / invalid file upload
        res = await client.post("/api/convert", files={"file": ("corrupt.bin", b"this is not an image at all", "application/octet-stream")})
        assert res.status_code == 400

        # 12. Error handling: Empty file upload
        res = await client.post("/api/convert", files={"file": ("empty.jpg", b"", "image/jpeg")})
        assert res.status_code == 400

        # 13. Concurrency Stress Test: 10 parallel status & preview requests
        async def fetch_status():
            return await client.get("/api/status")
        async def fetch_preview():
            return await client.get("/api/default-preview")
            
        tasks = [fetch_status() for _ in range(5)] + [fetch_preview() for _ in range(5)]
        concurrent_results = await asyncio.gather(*tasks)
        for r in concurrent_results:
            assert r.status_code == 200
            assert len(r.text) > 0

    print("✓ FastAPI Test: All 13 API endpoints, error paths & concurrency stress verified")

# ==========================================
# 4. Storage & Pruning Routine Tests
# ==========================================

def test_storage_cleanup():
    """Tests automatic pruning of old upload files."""
    # Create 15 dummy files in UPLOADS_DIR
    dummy_files = []
    for i in range(15):
        p = UPLOADS_DIR / f"test_dummy_{i:02d}.jpg"
        p.write_bytes(b"dummy")
        dummy_files.append(p)
        
    cleanup_old_uploads(max_files=5)
    remaining = list(UPLOADS_DIR.glob("test_dummy_*.jpg"))
    assert len(remaining) <= 5
    
    # Clean up remaining test dummies
    for f in remaining:
        f.unlink(missing_ok=True)
        
    print("✓ Storage Test: Automatic LRU file pruning passed")

def test_cv_digital_clean_mode():
    """Tests fast Digital Clean Mode bypassing perspective warp and shadow removal."""
    img = np.ones((450, 800, 3), dtype=np.uint8) * 255
    cv2.rectangle(img, (50, 50), (750, 120), (15, 23, 42), 3)
    _, enc = cv2.imencode(".png", img)
    res = process_sketch_pipeline(enc.tobytes(), input_mode="digital")
    assert res["mode"] == "digital"
    assert res["detected_paper"] is False
    assert res["is_blurry"] is False
    assert res["original_shape"] == res["processed_shape"]
    print("✓ CV Test 8: Digital Clean Mode pipeline passed")

def test_security_and_validation_regressions():
    """Tests React component_name sanitization and API key length validation."""
    malicious_jsx = convert_to_react_component("<div>ok</div>", component_name="MyApp; alert(1)")
    assert "export default function MyAppalert1()" in malicious_jsx
    fn_header = malicious_jsx.split("export default function")[1].split("return")[0]
    assert ";" not in fn_header

    digit_jsx = convert_to_react_component("<div>ok</div>", component_name="123Test")
    assert "export default function App123Test()" in digit_jsx

    async def _check_save_key():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r = await client.post("/api/save-key", json={"api_key": "short"})
            assert r.status_code == 400, f"Expected 400 for short key, got {r.status_code}"

    asyncio.run(_check_save_key())
    print("✓ Security & Validation Regression Test passed")

if __name__ == "__main__":
    print("\n🚀 RUNNING COMPREHENSIVE TEST SUITE (Sketch to Live Code AI)...")
    print("=" * 65)
    test_cv_rotated_paper()
    test_cv_edge_touching_paper()
    test_cv_shadow_removal()
    test_cv_various_formats()
    test_cv_sharpness_detection()
    test_cv_extreme_cases()
    test_sharpness_uniform_and_boundary_cases()
    test_cv_digital_clean_mode()
    test_security_and_validation_regressions()
    test_jsx_sanitization()
    test_image_placeholder_replacement()
    test_html_markdown_extraction_variations()
    test_react_export_generator()
    test_rtl_and_ltr_pipeline()
    test_persian_mixed_and_diacritics()
    test_localstorage_persistence_engine()
    test_gemini_safe_response_parser()
    asyncio.run(test_refine_offline_smart_heuristics())
    asyncio.run(test_fastapi_full_endpoints())
    test_storage_cleanup()
    print("=" * 65)
    print("🎉 ALL 18 TEST PHASES PASSED WITH ZERO ERRORS!\n")
