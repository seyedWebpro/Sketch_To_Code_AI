import asyncio
import os
import sys
import io
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from PIL import Image
from core.camera import process_sketch_pipeline, detect_paper_contour, remove_shadows_and_enhance
from core.code_cleaner import clean_and_enrich_code, has_persian_text, extract_html_code
from core.vision_agent import generate_offline_mock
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
        
    print("✓ All FastAPI endpoints successfully tested")

if __name__ == "__main__":
    test_camera_pipeline()
    test_code_cleaner_rtl()
    test_code_cleaner_ltr()
    test_offline_mock_generator()
    asyncio.run(test_fastapi_endpoints())
    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY!")
