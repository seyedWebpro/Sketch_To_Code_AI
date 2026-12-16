import asyncio
import os
import sys
import io
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from PIL import Image
from core.camera import process_sketch_pipeline, detect_paper_contour, remove_shadows_and_enhance, resize_for_vision_llm, detect_paper_preview
from core.code_cleaner import clean_and_enrich_code, has_persian_text, extract_html_code, convert_to_react_component
from core.vision_agent import generate_offline_mock, apply_search_replace_patches
from core.providers import resolve_provider, GeminiProvider, OpenAICompatibleProvider, AnthropicProvider
from main import app
import httpx

def test_camera_pipeline():
    sample_path = BASE_DIR / "static/samples/sample_landing.png"
    assert sample_path.exists(), "Sample sketch file must exist"
    
    with open(sample_path, "rb") as f:
        img_bytes = f.read()
        
    result = process_sketch_pipeline(img_bytes)
    assert "processed_bytes" in result
    assert len(result["processed_bytes"]) > 0
    assert "detected_paper" in result
    assert result["processed_shape"]["width"] > 0
    assert result["processed_shape"]["height"] > 0
    print(f"✓ Camera pipeline passed: shape={result['processed_shape']}")

def test_code_cleaner_rtl():
    persian_sample = """```html
    <div class="p-6">
        <h1 class="text-2xl font-bold">ورود به حساب کاربری</h1>
        <p class="text-slate-600">اطلاعات خود را وارد نمایید</p>
        <button class="bg-indigo-600 text-white px-4 py-2">ارسال</button>
    </div>
    ```"""
    
    cleaned = clean_and_enrich_code(persian_sample, title="تست فارسی")
    assert 'dir="rtl"' in cleaned
    assert 'lang="fa"' in cleaned
    assert 'Vazirmatn' in cleaned
    assert 'cdn.tailwindcss.com' in cleaned
    assert 'showToast' in cleaned
    print("✓ Persian RTL & Vazirmatn injection passed")

def test_code_cleaner_ltr():
    english_sample = """```html
    <div class="p-6">
        <h1 class="text-2xl font-bold">Welcome to SaaS Platform</h1>
        <button class="bg-indigo-600 text-white px-4 py-2">Get Started</button>
    </div>
    ```"""
    
    cleaned = clean_and_enrich_code(english_sample, title="English Test")
    assert 'dir="ltr"' in cleaned
    assert 'lang="en"' in cleaned
    assert 'Inter' in cleaned
    assert 'cdn.tailwindcss.com' in cleaned
    print("✓ English LTR & Inter font injection passed")

def test_offline_mock_generator():
    mock_html = generate_offline_mock()
    assert "<!DOCTYPE html>" in mock_html
    assert "cdn.tailwindcss.com" in mock_html
    assert "showToast" in mock_html
    print("✓ Offline interactive mock passed")

async def test_fastapi_endpoints():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        # 1. Test Home Page
        res = await client.get("/")
        assert res.status_code == 200
        assert "Sketch to Live Code AI" in res.text
        
        # 2. Test API Status
        res = await client.get("/api/status")
        assert res.status_code == 200
        data = res.json()
        assert "status" in data
        assert data["status"] == "online"
        
        # 3. Test Default Preview
        res = await client.get("/api/default-preview")
        assert res.status_code == 200
        data = res.json()
        assert "html" in data
        assert len(data["html"]) > 100
        
        # 4. Test Sample Conversion
        res = await client.get("/api/sample/landing")
        assert res.status_code == 200
        sample_data = res.json()
        assert sample_data["success"] is True
        assert "html" in sample_data
        assert "processed_image_url" in sample_data

        # 5. Test SSE Streaming Conversion (/api/convert/stream)
        sample_path = BASE_DIR / "static/samples/sample_landing.png"
        with open(sample_path, "rb") as f:
            sample_bytes = f.read()
        res = await client.post(
            "/api/convert/stream",
            files={"file": ("landing.png", sample_bytes, "image/png")},
            data={"mode": "digital"},
        )
        assert res.status_code == 200
        assert "text/event-stream" in res.headers.get("content-type", "")
        assert '"type": "cv"' in res.text
        assert '"type": "done"' in res.text

        # 6. Test SSE Streaming Refinement (/api/refine/stream)
        res = await client.post(
            "/api/refine/stream",
            json={"current_html": "<div><button class='bg-indigo-600'>Click</button></div>", "instruction": "قرمز"},
        )
        assert res.status_code == 200
        assert '"type": "done"' in res.text

        # 7. Test XSS-safe showToast in generated HTML
        assert "toast.innerHTML" not in sample_data["html"]
        assert "msgSpan.textContent" in sample_data["html"]

        # 8. Test Priority 3: Smart LLM Resize, Live Preview, & Two-Stage Blueprint
        import json as _json
        import numpy as np
        import cv2 as _cv2
        big_img = np.zeros((2000, 3000, 3), dtype=np.uint8)
        resized = resize_for_vision_llm(big_img, max_dim=1536)
        assert max(resized.shape[:2]) == 1536, f"Expected max_dim 1536, got {resized.shape}"
        assert resize_for_vision_llm(big_img, max_dim=0).shape == big_img.shape

        # Rotated paper polygon detection in detect_paper_preview
        paper_canvas = np.zeros((600, 800, 3), dtype=np.uint8) + 35
        quad = np.array([[180, 120], [640, 90], [610, 500], [140, 460]], dtype=np.int32)
        _cv2.fillPoly(paper_canvas, [quad], (245, 245, 245))
        _, paper_enc = _cv2.imencode(".jpg", paper_canvas)
        preview_res = detect_paper_preview(paper_enc.tobytes())
        assert preview_res["detected"] is True and len(preview_res["polygon"]) == 4
        for nx, ny in preview_res["polygon"]:
            assert 0.0 <= nx <= 1.0 and 0.0 <= ny <= 1.0

        res = await client.post("/api/detect-preview", files={"file": ("paper.jpg", paper_enc.tobytes(), "image/jpeg")})
        assert res.status_code == 200 and res.json()["detected"] is True

        res = await client.post("/api/blueprint", files={"file": ("landing.png", sample_bytes, "image/png")})
        assert res.status_code == 200
        bp = res.json()["blueprint"]
        assert "sections" in bp and len(bp["sections"]) > 0

        # Two-stage: pass blueprint into /api/convert/stream
        res = await client.post(
            "/api/convert/stream",
            files={"file": ("landing.png", sample_bytes, "image/png")},
            data={"mode": "digital", "blueprint": _json.dumps(bp, ensure_ascii=False)},
        )
        assert res.status_code == 200 and '"type": "done"' in res.text

    print("✓ All FastAPI endpoints (including SSE streaming, P2 preview/blueprint & security checks) successfully tested")

def test_p1_surgical_patch_react_and_providers():
    # 1. Idempotent clean_and_enrich_code (including 'Interactive' title edge case & offline fallback CSS)
    once = clean_and_enrich_code("<html><head><title>Interactive App</title></head><body><div class='p-4'>Hello</div></body></html>")
    assert "fonts.googleapis.com/css2?family=Inter" in once, "Title 'Interactive' must not skip Inter font injection"
    assert ".max-w-5xl" in once and ".rounded-xl" in once, "Offline fallback CSS utilities must be injected"
    twice = clean_and_enrich_code(once)
    assert twice.count("__app_toast_container") == once.count("__app_toast_container") == 2, "clean_and_enrich_code must be idempotent"
    assert twice.count("/* Fallback basics */") == 1, "Fallback CSS must not be duplicated"

    # 2. Surgical SEARCH/REPLACE patching
    base_html = "<div>\n  <button class=\"bg-indigo-600\">Save</button>\n  <p>Keep me</p>\n</div>"
    patch = "<<<<<<< SEARCH\n  <button class=\"bg-indigo-600\">Save</button>\n=======\n  <button class=\"bg-emerald-600\">Saved</button>\n>>>>>>> REPLACE"
    patched = apply_search_replace_patches(base_html, patch)
    assert patched is not None
    assert "bg-emerald-600" in patched
    assert "<p>Keep me</p>" in patched
    assert apply_search_replace_patches(base_html, "<<<<<<< SEARCH\nmissing\n=======\nx\n>>>>>>> REPLACE") is None

    # 3. Upgraded React JSX export (styles, comments, useEffect)
    sample_html = '<body><!-- hero --><div style="color: red; font-size: 14px" class="p-4">Hi</div><script>console.log("init");</script></body>'
    jsx = convert_to_react_component(sample_html, component_name="HeroBox")
    assert "{/* hero */}" in jsx
    assert "style={{ color: 'red', fontSize: '14px' }}" in jsx
    assert "useEffect" in jsx
    assert 'console.log("init")' in jsx

    # 4. Multi-Provider resolution
    p_gem, _ = resolve_provider("gemini-2.0-flash")
    p_oai, _ = resolve_provider("gpt-4o")
    p_ant, _ = resolve_provider("claude-3-5-sonnet-20241022")
    p_oll, m_oll = resolve_provider("ollama/qwen2.5-vl")
    assert isinstance(p_gem, GeminiProvider)
    assert isinstance(p_oai, OpenAICompatibleProvider) and not p_oai.is_local
    assert isinstance(p_ant, AnthropicProvider)
    assert isinstance(p_oll, OpenAICompatibleProvider) and p_oll.is_local and m_oll == "qwen2.5-vl"
    print("✓ Priority 2 (idempotency, surgical patch, React JSX, multi-provider) passed")


if __name__ == "__main__":
    test_camera_pipeline()
    test_code_cleaner_rtl()
    test_code_cleaner_ltr()
    test_offline_mock_generator()
    test_p1_surgical_patch_react_and_providers()
    asyncio.run(test_fastapi_endpoints())
    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY!")
