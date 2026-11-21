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
    remove_shadows_and_enhance
)
from core.code_cleaner import (
    clean_and_enrich_code,
    has_persian_text,
    extract_html_code,
    sanitize_jsx_attributes,
    fix_broken_image_sources,
    convert_to_react_component
)
from core.vision_agent import generate_offline_mock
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

        # 5. All 3 sample sketch endpoints
        for sample in ["landing", "dashboard", "form"]:
            res = await client.get(f"/api/sample/{sample}")
            assert res.status_code == 200
            data = res.json()
            assert data["success"] is True
            assert "html" in data
            assert "processed_image_url" in data

        # 6. Error handling: 404 for unknown sample
        res = await client.get("/api/sample/unknown_xyz")
        assert res.status_code == 404

        # 7. Error handling: 400 for empty API key
        res = await client.post("/api/save-key", json={"api_key": ""})
        assert res.status_code == 400

        # 8. Multipart File Upload Convert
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

    print("✓ FastAPI Test: All 8 API endpoints & error paths verified")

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

if __name__ == "__main__":
    print("\n🚀 RUNNING COMPREHENSIVE TEST SUITE (Sketch to Live Code AI)...")
    print("=" * 65)
    test_cv_rotated_paper()
    test_cv_edge_touching_paper()
    test_cv_shadow_removal()
    test_cv_various_formats()
    test_jsx_sanitization()
    test_image_placeholder_replacement()
    test_react_export_generator()
    test_rtl_and_ltr_pipeline()
    asyncio.run(test_fastapi_full_endpoints())
    test_storage_cleanup()
    print("=" * 65)
    print("🎉 ALL 10 TEST PHASES PASSED WITH ZERO ERRORS!\n")
