import os
import uuid
import json
import glob
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, File, UploadFile, Form, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import (
    BASE_DIR, STATIC_DIR, TEMPLATES_DIR, UPLOADS_DIR,
    HOST, PORT, get_api_key, save_api_key, DEFAULT_MODEL
)
from core.camera import process_sketch_pipeline, detect_paper_preview
from core.code_cleaner import convert_to_react_component
from core.vision_agent import (
    generate_code_from_sketch,
    generate_offline_mock,
    refine_existing_code,
    stream_code_from_sketch,
    stream_refine_existing_code,
    generate_react_component_from_html,
    extract_layout_blueprint,
    close_http_client,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_http_client()


app = FastAPI(
    title="Sketch to Live Code AI",
    description="Live paper sketch and wireframe to interactive running web software",
    version="2.1.0",
    lifespan=lifespan,
)

# CORS Middleware (restricted to local studio origins; credentials disabled)
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        f"http://127.0.0.1:{PORT},http://localhost:{PORT},http://127.0.0.1:3000,http://localhost:3000",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Mount Static Files and Uploads
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Templates
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

class ApiKeyPayload(BaseModel):
    api_key: str

class ExportReactPayload(BaseModel):
    html: str
    component_name: Optional[str] = "LiveSketchApp"

class RefinePayload(BaseModel):
    current_html: str
    instruction: str
    model: Optional[str] = None

def cleanup_old_uploads(max_files: int = 40):
    """Keeps the uploads directory lean by pruning oldest images."""
    try:
        files = sorted(UPLOADS_DIR.glob("*.jpg"), key=os.path.getmtime)
        if len(files) > max_files:
            for old_file in files[:-max_files]:
                old_file.unlink(missing_ok=True)
    except Exception as e:
        print("Upload cleanup notice:", e)

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Renders the main dual-pane studio."""
    return templates.TemplateResponse("index.html", {"request": request, "default_model": DEFAULT_MODEL})

@app.get("/api/status")
async def get_status():
    """Checks whether the Gemini API key is configured."""
    key = get_api_key()
    has_key = bool(key and len(key.strip()) > 10)
    return {
        "status": "online",
        "has_key": has_key,
        "default_model": DEFAULT_MODEL
    }

def _write_bytes_sync(path: Path, data: bytes) -> None:
    with open(path, "wb") as f:
        f.write(data)


def _read_bytes_sync(path: Path) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _is_local_client(request: Request) -> bool:
    if request.client is None or not request.client.host:
        return True
    return request.client.host in ("127.0.0.1", "::1", "localhost", "testclient")


def _sse_event(payload: dict) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


@app.post("/api/save-key")
async def set_api_key(payload: ApiKeyPayload, request: Request):
    """Saves the user-provided Gemini API key (localhost only)."""
    if not _is_local_client(request):
        raise HTTPException(
            status_code=403,
            detail="تنظیم کلید API فقط از طریق localhost مجاز است."
        )
    key = payload.api_key.strip()
    if not key or len(key) <= 10:
        raise HTTPException(
            status_code=400,
            detail="کلید API نامعتبر است. لطفاً کلید کامل Google Gemini API را وارد کنید."
        )
    await asyncio.to_thread(save_api_key, key)
    return {"success": True, "message": "API key successfully saved."}

@app.get("/api/default-preview")
async def get_default_preview():
    """Returns the default initial app preview."""
    mock_html = generate_offline_mock()
    return {"html": mock_html}

@app.get("/api/app-config")
async def get_app_config():
    """Mock configuration for prototype apps."""
    return {"theme": "dark", "locale": "fa", "version": "2.1.0", "status": "active"}

@app.post("/api/auth/login-otp")
async def mock_login_otp():
    """Mock OTP endpoint for prototype forms."""
    return {"success": True, "message": "کد تایید پیامکی (OTP) برای شما ارسال شد.", "code": "1234"}

@app.post("/api/auth/verify-otp")
async def mock_verify_otp():
    """Mock OTP verification endpoint for prototype forms."""
    return {
        "success": True,
        "message": "ورود با موفقیت انجام شد. خوش آمدید!",
        "user": {
            "name": "علی محمدی",
            "phone": "09123456789",
            "role": "کاربر ویژه"
        },
        "token": "mock_jwt_token_auth_verified_98765"
    }

@app.get("/api/auth/me")
async def mock_auth_me():
    """Mock current user endpoint."""
    return {
        "authenticated": True,
        "user": {
            "name": "علی محمدی",
            "phone": "09123456789",
            "role": "کاربر ویژه"
        }
    }



@app.post("/api/detect-preview")
async def detect_preview_endpoint(file: UploadFile = File(...)):
    """Lightweight OpenCV contour + sharpness preview for live webcam overlay."""
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="فایل ارسالی خالی است.")
    try:
        preview = await asyncio.to_thread(detect_paper_preview, raw_bytes)
        return {"success": True, **preview}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))


@app.post("/api/blueprint")
async def extract_blueprint_endpoint(
    file: UploadFile = File(...),
    instruction: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
    mode: Optional[str] = Form("paper"),
):
    """Stage 1 of two-stage generation: returns structured JSON layout blueprint."""
    prep = await _prepare_conversion_inputs(file, instruction, mode)
    bp_result = await extract_layout_blueprint(
        image_bytes=prep["processed_bytes"],
        custom_instruction=prep["effective_instruction"],
        model_name=model or DEFAULT_MODEL,
    )
    return {
        "success": True,
        "blueprint": bp_result["blueprint"],
        "model_used": bp_result["model_used"],
        **prep["cv_meta"],
    }


@app.post("/api/export-react")
async def export_react(payload: ExportReactPayload):
    """Converts generated HTML code into a modular React JSX functional component (AI + deterministic fallback)."""
    result = await generate_react_component_from_html(
        payload.html,
        component_name=payload.component_name or "LiveSketchApp",
    )
    return result

@app.post("/api/refine")
async def refine_code_endpoint(payload: RefinePayload):
    """
    Surgically modifies existing code without rescanning the image,
    preserving all existing styling, layout, and functionality.
    """
    if not payload.instruction.strip():
        raise HTTPException(status_code=400, detail="دستور تغییرات نمی‌تواند خالی باشد.")
    if not payload.current_html.strip():
        raise HTTPException(status_code=400, detail="کد اولیه برای اعمال تغییرات وجود ندارد.")
        
    result = await refine_existing_code(
        current_html=payload.current_html,
        instruction=payload.instruction.strip(),
        model_name=payload.model or DEFAULT_MODEL
    )
    
    return {
        "success": True,
        "html": result["html"],
        "model_used": result.get("model_used", DEFAULT_MODEL),
        "message": result.get("message", "تغییرات با موفقیت روی کد اعمال شد.")
    }

@app.post("/api/refine/stream")
async def refine_code_stream_endpoint(payload: RefinePayload):
    """Streams surgical code refinement updates over Server-Sent Events (SSE)."""
    if not payload.instruction.strip():
        raise HTTPException(status_code=400, detail="دستور تغییرات نمی‌تواند خالی باشد.")
    if not payload.current_html.strip():
        raise HTTPException(status_code=400, detail="کد اولیه برای اعمال تغییرات وجود ندارد.")

    async def event_generator():
        async for event in stream_refine_existing_code(
            current_html=payload.current_html,
            instruction=payload.instruction.strip(),
            model_name=payload.model or DEFAULT_MODEL,
        ):
            if event.get("type") == "done":
                event["success"] = True
            yield _sse_event(event)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _prepare_conversion_inputs(
    file: UploadFile,
    instruction: Optional[str],
    mode: Optional[str],
    blueprint: Optional[str] = None,
) -> dict:
    """Reads upload, runs OpenCV preprocessing off the event loop, and persists artifacts."""
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="فایل ارسالی خالی است.")

    if len(raw_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="حجم تصویر ارسالی بیش از حد مجاز (۲۵ مگابایت) است.")

    file_id = str(uuid.uuid4())[:8]
    raw_filename = f"raw_{file_id}.jpg"
    proc_filename = f"proc_{file_id}.jpg"

    raw_path = UPLOADS_DIR / raw_filename
    proc_path = UPLOADS_DIR / proc_filename

    await asyncio.to_thread(_write_bytes_sync, raw_path, raw_bytes)

    input_mode = "digital" if (mode and mode.strip().lower() == "digital") else "paper"

    try:
        cv_result = await asyncio.to_thread(process_sketch_pipeline, raw_bytes, input_mode)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"فایل انتخاب شده تصویر معتبری نیست: {str(ve)}")

    processed_bytes = cv_result["processed_bytes"]
    await asyncio.to_thread(_write_bytes_sync, proc_path, processed_bytes)
    await asyncio.to_thread(cleanup_old_uploads)

    effective_instruction = instruction or ""
    if input_mode == "digital":
        digital_hint = "Input is a clean digital wireframe/UI design (Canvas/Paint/Figma/Screenshot). Preserve crisp structure and exact layout proportions."
        effective_instruction = f"{digital_hint}\n{effective_instruction}".strip()
    if blueprint and blueprint.strip():
        effective_instruction = f"{effective_instruction}\n\nStructured Layout Blueprint (follow these sections & hierarchy):\n{blueprint.strip()}".strip()

    return {
        "processed_bytes": processed_bytes,
        "effective_instruction": effective_instruction,
        "cv_meta": {
            "detected_paper": cv_result["detected_paper"],
            "mode": cv_result.get("mode", input_mode),
            "raw_image_url": f"/uploads/{raw_filename}",
            "processed_image_url": f"/uploads/{proc_filename}",
            "original_shape": cv_result["original_shape"],
            "processed_shape": cv_result["processed_shape"],
            "sharpness_score": cv_result.get("sharpness_score", 0.0),
            "is_blurry": cv_result.get("is_blurry", False),
        },
    }


@app.post("/api/convert")
async def convert_sketch(
    file: UploadFile = File(...),
    instruction: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
    mode: Optional[str] = Form("paper"),
    blueprint: Optional[str] = Form(None),
):
    """
    Main conversion endpoint:
    1. Reads raw sketch bytes (from webcam snapshot, file upload, clipboard paste, or digital canvas).
    2. Runs OpenCV preprocessing off the event loop.
    3. Sends enhanced drawing to Gemini Vision model.
    4. Returns URLs for inspection and live running code.
    """
    try:
        prep = await _prepare_conversion_inputs(file, instruction, mode, blueprint=blueprint)
        llm_result = await generate_code_from_sketch(
            image_bytes=prep["processed_bytes"],
            custom_instruction=prep["effective_instruction"],
            model_name=model or DEFAULT_MODEL
        )
        return {
            "success": True,
            "html": llm_result["html"],
            "model_used": llm_result.get("model_used", DEFAULT_MODEL),
            "message": llm_result.get("message", "کد با موفقیت تولید شد."),
            **prep["cv_meta"],
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/convert/stream")
async def convert_sketch_stream(
    file: UploadFile = File(...),
    instruction: Optional[str] = Form(None),
    model: Optional[str] = Form(None),
    mode: Optional[str] = Form("paper"),
    blueprint: Optional[str] = Form(None),
):
    """
    Streaming conversion endpoint over SSE:
    Emits `cv` metadata immediately after OpenCV preprocessing, followed by `chunk` events
    as Gemini streams tokens, and a final `done` event with the cleaned HTML.
    """
    try:
        prep = await _prepare_conversion_inputs(file, instruction, mode, blueprint=blueprint)
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

    async def event_generator():
        yield _sse_event({"type": "cv", **prep["cv_meta"]})
        async for event in stream_code_from_sketch(
            image_bytes=prep["processed_bytes"],
            custom_instruction=prep["effective_instruction"],
            model_name=model or DEFAULT_MODEL,
        ):
            if event.get("type") == "done":
                event["success"] = True
            yield _sse_event(event)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/sample/{sample_name}")
async def get_sample_conversion(sample_name: str):
    """Loads a pre-packaged sample sketch, processes it and returns live code."""
    valid_samples = ["landing", "dashboard", "form"]
    if sample_name not in valid_samples:
        raise HTTPException(status_code=404, detail="Sample not found.")
        
    sample_file = STATIC_DIR / "samples" / f"sample_{sample_name}.png"
    if not sample_file.exists():
        raise HTTPException(status_code=404, detail="Sample file missing on disk.")
        
    sample_bytes = await asyncio.to_thread(_read_bytes_sync, sample_file)
        
    file_id = f"sample_{sample_name}"
    raw_filename = f"raw_{file_id}.jpg"
    proc_filename = f"proc_{file_id}.jpg"
    
    raw_path = UPLOADS_DIR / raw_filename
    proc_path = UPLOADS_DIR / proc_filename
    
    await asyncio.to_thread(_write_bytes_sync, raw_path, sample_bytes)
    cv_result = await asyncio.to_thread(process_sketch_pipeline, sample_bytes)
    processed_bytes = cv_result["processed_bytes"]
    await asyncio.to_thread(_write_bytes_sync, proc_path, processed_bytes)
        
    llm_result = await generate_code_from_sketch(
        image_bytes=processed_bytes,
        custom_instruction=f"Sample {sample_name} wireframe",
        model_name=DEFAULT_MODEL
    )
    
    return {
        "success": True,
        "html": llm_result["html"],
        "model_used": llm_result.get("model_used", DEFAULT_MODEL),
        "message": f"اتود نمونه {sample_name} با موفقیت پردازش شد.",
        "detected_paper": cv_result["detected_paper"],
        "raw_image_url": f"/uploads/{raw_filename}",
        "processed_image_url": f"/uploads/{proc_filename}",
        "sharpness_score": cv_result.get("sharpness_score", 0.0),
        "is_blurry": cv_result.get("is_blurry", False)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT, reload=True)
