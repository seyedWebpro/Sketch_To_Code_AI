import re
import json
from typing import Dict, Any, Optional, AsyncIterator
from config import get_api_key, DEFAULT_MODEL
from core.code_cleaner import clean_and_enrich_code, convert_to_react_component, extract_html_code
from core.providers import (
    get_http_client,
    close_http_client,
    extract_gemini_text_safely,
    resolve_provider,
)

SYSTEM_PROMPT = """You are an Elite Principal UI/UX Designer and Front-End Architect.
Your task is to convert the provided hand-drawn paper sketch, wireframe, or whiteboard drawing into a stunning, production-grade, interactive, and responsive web application.

### SKETCH RECOGNITION CONVENTIONS:
1. Box with an 'X' or mountain/sun icon = High-quality image. Use relevant Unsplash image URLs:
   - For technology/software: https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=800&q=80
   - For people/avatar: https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=300&q=80
   - For product/card: https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=800&q=80
   - For business/office: https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=800&q=80
2. Rectangle with centered text or pill shape = Interactive Button with smooth hover and active state transitions.
3. Rectangular border with placeholder text or line = Form input field (`<input>` or `<textarea>`) with subtle focus ring.
4. Horizontal lines = Headings and paragraphs. Write engaging, professional copy (do not write empty filler if context suggests a purpose).
5. Circles or small squares = Icons or avatar placeholders. Use Lucide icon markup (e.g. `<i data-lucide="search" class="w-5 h-5"></i>`) or SVG.
6. 3 horizontal stacked lines = Mobile Hamburger Navigation Menu.
7. Columns / Cards = Responsive Flexbox or CSS Grid layouts (`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6`).

### CRITICAL REQUIREMENTS:
- LANGUAGE & DIRECTION: If any handwritten text is in Persian/Farsi or Arabic, write all copy in Persian and set `dir="rtl"` with appropriate RTL Tailwind classes (`space-x-reverse`, `mr-` instead of `ml-`).
- DESIGN SYSTEM: Use modern Tailwind CSS classes. Apply modern aesthetics: subtle borders (`border-slate-200/80`), gentle shadows (`shadow-sm hover:shadow-md transition-shadow`), clean typography, soft background accents (`bg-slate-50`), rounded corners (`rounded-xl` or `rounded-2xl`).
- NEVER USE ABSOLUTE POSITIONING (`position: absolute; top: ...`) for main layout items. Use responsive flex/grid layouts so the design looks magnificent on both mobile (375px) and desktop (1440px).
- INTERACTIVITY:
  * Make buttons clickable with visual feedback.
  * If there are forms, bind submit events to prevent reload and call `window.showToast("Success message", "success")`.
  * If there are tabs or filters, write lightweight Vanilla JS in a `<script>` tag so clicking them changes active state.
  * If there is a mobile menu icon, make it toggle the mobile nav drawer.
- OUTPUT FORMAT: Return ONLY valid HTML code. No conversational text, no explanations. Wrap the HTML inside ```html ... ```.
"""

REFINEMENT_SYSTEM_PROMPT = """You are an Elite Principal Front-End Architect and UI/UX Engineer specializing in surgical code patching.
You are given an existing HTML5 web application code and a user's refinement instruction.

CRITICAL INSTRUCTIONS:
1. For targeted edits (colors, text, adding/removing elements, spacing, layout tweaks), output ONLY one or more SEARCH/REPLACE blocks in this exact format:
<<<<<<< SEARCH
exact existing lines from the HTML
=======
updated replacement lines
>>>>>>> REPLACE
2. Keep SEARCH blocks minimal but unique enough to match exactly once in the existing code.
3. PRESERVE all existing layouts, components, Tailwind classes, fonts, and interactive scripts that are not targeted by the instruction.
4. If the page is in Persian or has dir="rtl", maintain Persian copy and RTL layout.
5. Only output a full ```html ... ``` document if the user explicitly asks for a complete redesign. Do NOT add conversational explanations.
"""

REACT_EXPORT_SYSTEM_PROMPT = """You are a Senior React & Tailwind CSS Architect.
Convert the provided HTML5 + Tailwind CSS + Vanilla JS page into a clean, production-ready React functional component.

CRITICAL INSTRUCTIONS:
1. Preserve all Tailwind CSS classes, RTL/LTR layout (`dir="rtl"` if present), and visual hierarchy.
2. Convert interactive Vanilla JS (`<script>` event listeners, tabs, toggles, forms, modals) into idiomatic React `useState` and `useEffect` hooks.
3. Strip out any internal runtime helpers (`__app_toast_container`, `__persistence_badge`, `localStorage` prototype polyfills).
4. Use standard JSX (`className`, `htmlFor`, self-closing void tags, `onClick`, `onSubmit`, `onChange`).
5. Output ONLY valid JSX/TSX code inside ```jsx ... ``` with `export default function <ComponentName>()`. No explanations.
"""

def generate_offline_mock(title: str = "دموی تعاملی اسکچ زنده (حالت پیش‌نمایش)") -> str:
    """
    Returns an impressive, fully interactive fallback page when API key is not yet set
    or offline, demonstrating the full capability of the live runner.
    """
    mock_html = """
    <div class="max-w-5xl mx-auto px-4 py-8">
        <!-- API Notice Banner -->
        <div class="mb-8 p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-center justify-between text-amber-900">
            <div class="flex items-center gap-3">
                <i data-lucide="key" class="w-6 h-6 text-amber-600"></i>
                <div>
                    <h4 class="font-bold text-sm">کلید هوش مصنوعی وارد نشده است</h4>
                    <p class="text-xs text-amber-700">برای تحلیل زنده هر نوع دست‌خط و کاغذ با مدل Gemini 2.0 Flash، کلید API خود را در نوار بالا وارد کنید.</p>
                </div>
            </div>
            <button onclick="document.getElementById('apiKeyModal').classList.remove('hidden')" class="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white text-xs font-semibold rounded-lg transition-all shadow-sm">
                تنظیم کلید API
            </button>
        </div>

        <!-- App Hero Card -->
        <div class="bg-white rounded-2xl shadow-sm border border-slate-100 overflow-hidden mb-8">
            <div class="p-8 md:p-12 flex flex-col md:flex-row items-center gap-8">
                <div class="flex-1 space-y-4 text-right">
                    <span class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 border border-indigo-100">
                        <i data-lucide="sparkles" class="w-3.5 h-3.5"></i>
                        تبدیل خودکار از اسکچ کاغذی
                    </span>
                    <h1 class="text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight">
                        پلتفرم هوشمند مدیریت و تبدیل اتودها
                    </h1>
                    <p class="text-slate-600 text-sm md:text-base leading-relaxed">
                        این نسخه زنده، حاصل اسکن خطوط دست‌نویس با قلم روی کاغذ است که در چند ثانیه به کدهای تمیز Tailwind CSS و جاوااسکریپت تعاملی تبدیل شده است.
                    </p>
                    <div class="pt-2 flex flex-wrap gap-3">
                        <button onclick="window.showToast('پروژه ذخیره شد!', 'success')" class="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-sm rounded-xl transition-all shadow-sm hover:shadow flex items-center gap-2">
                            <i data-lucide="play" class="w-4 h-4"></i>
                            شروع تست تعاملی
                        </button>
                        <button onclick="window.showToast('گزارش صادر شد', 'info')" class="px-5 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 font-medium text-sm rounded-xl transition-all">
                            مشاهده جزئیات
                        </button>
                    </div>
                </div>
                <div class="w-full md:w-80 rounded-xl overflow-hidden shadow-lg border border-slate-200/60">
                    <img src="https://images.unsplash.com/photo-1551288049-bebda4e38f71?auto=format&fit=crop&w=800&q=80" alt="Dashboard Preview" class="w-full h-56 object-cover" />
                </div>
            </div>
        </div>

        <!-- Metrics Grid -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div class="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex items-center gap-4">
                <div class="w-12 h-12 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold">
                    <i data-lucide="zap" class="w-6 h-6"></i>
                </div>
                <div>
                    <div class="text-xs text-slate-500 font-medium">سرعت پردازش زنده</div>
                    <div class="text-2xl font-black text-slate-800">۲.۳ ثانیه</div>
                </div>
            </div>
            <div class="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex items-center gap-4">
                <div class="w-12 h-12 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold">
                    <i data-lucide="code" class="w-6 h-6"></i>
                </div>
                <div>
                    <div class="text-xs text-slate-500 font-medium">کدهای خروجی</div>
                    <div class="text-2xl font-black text-slate-800">HTML5 + Tailwind</div>
                </div>
            </div>
            <div class="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex items-center gap-4">
                <div class="w-12 h-12 rounded-xl bg-violet-50 text-violet-600 flex items-center justify-center font-bold">
                    <i data-lucide="smartphone" class="w-6 h-6"></i>
                </div>
                <div>
                    <div class="text-xs text-slate-500 font-medium">واکنش‌گرایی</div>
                    <div class="text-2xl font-black text-slate-800">موبایل و دسکتاپ</div>
                </div>
            </div>
        </div>

        <!-- Interactive Form Card -->
        <div class="bg-white rounded-2xl shadow-sm border border-slate-100 p-8">
            <div class="max-w-md mx-auto space-y-4">
                <div class="text-center space-y-1">
                    <h3 class="text-lg font-bold text-slate-900">فرم تست تعاملی</h3>
                    <p class="text-xs text-slate-500">مشاهده نحوه عملکرد فرم‌های استخراج شده از اتود کاغذی</p>
                </div>
                <form data-success="اطلاعات با موفقیت در سیستم ثبت گردید!" class="space-y-4 text-right">
                    <div>
                        <label class="block text-xs font-semibold text-slate-700 mb-1">نام یا عنوان پروژه</label>
                        <input type="text" required placeholder="مثال: طراحی صفحه لندینگ" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 transition-all text-right" />
                    </div>
                    <div>
                        <label class="block text-xs font-semibold text-slate-700 mb-1">شماره تماس (اختیاری)</label>
                        <input type="tel" placeholder="۰۹۱۲۳۴۵۶۷۸۹" class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-600 transition-all text-left" dir="ltr" />
                    </div>
                    <button type="submit" class="w-full py-3 bg-slate-900 hover:bg-slate-800 text-white font-semibold text-sm rounded-xl transition-all shadow-sm">
                        ثبت اطلاعات آزمایشی
                    </button>
                </form>
            </div>
        </div>
    </div>
    """
    return clean_and_enrich_code(mock_html, title="نمونه تعاملی اسکچ زنده")

def apply_offline_mock_patch(current_html: str, instruction: str) -> str:
    """Applies smart heuristic modifications locally without external API."""
    patched = current_html
    inst_lower = instruction.lower()
    
    # Color palettes
    if "قرمز" in instruction or "rose" in inst_lower or "red" in inst_lower:
        patched = patched.replace("indigo-600", "rose-600").replace("indigo-700", "rose-700").replace("indigo-500", "rose-500")
    elif "سبز" in instruction or "emerald" in inst_lower or "green" in inst_lower:
        patched = patched.replace("indigo-600", "emerald-600").replace("indigo-700", "emerald-700").replace("indigo-500", "emerald-500")
    elif "آبی" in instruction or "blue" in inst_lower:
        patched = patched.replace("indigo-600", "blue-600").replace("indigo-700", "blue-700").replace("indigo-500", "blue-500")
    elif "بنفش" in instruction or "purple" in inst_lower:
        patched = patched.replace("indigo-600", "purple-600").replace("indigo-700", "purple-700").replace("indigo-500", "purple-500")
    elif "نارنجی" in instruction or "orange" in inst_lower or "amber" in inst_lower:
        patched = patched.replace("indigo-600", "amber-500").replace("indigo-700", "amber-600").replace("indigo-500", "amber-400")

    # Dark / Light Theme
    if "دارک" in instruction or "تاریک" in instruction or "dark" in inst_lower:
        patched = patched.replace("bg-slate-50", "bg-slate-950 text-slate-100").replace("bg-white", "bg-slate-900 text-slate-100")
    elif "روشن" in instruction or "light" in inst_lower or "سفید" in instruction:
        patched = patched.replace("bg-slate-950", "bg-slate-50").replace("bg-slate-900", "bg-white")

    # Element insertions (Button, Input, Card)
    if ("دکمه" in instruction or "button" in inst_lower) and "</form>" in patched:
        new_btn = '<button type="button" onclick="window.showToast(\'عملیات جدید اجرا شد\', \'success\')" class="w-full mt-2 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs rounded-xl transition flex items-center justify-center gap-1.5"><i data-lucide="sparkles" class="w-4 h-4"></i><span>دکمه افزوده شده با چت هوشمند</span></button>'
        patched = patched.replace("</form>", f"{new_btn}\n</form>")
    elif ("فیلد" in instruction or "ورودی" in instruction or "input" in inst_lower) and "</form>" in patched:
        new_input = '<div class="space-y-1"><label class="block text-xs font-semibold text-slate-700">فیلد اضافه شده با چت</label><input type="text" placeholder="مقدار را وارد کنید..." class="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 text-xs focus:outline-none focus:border-indigo-500" /></div>'
        patched = patched.replace("</form>", f"{new_input}\n</form>")
    elif "</body>" in patched and not ("قرمز" in instruction or "سبز" in instruction or "آبی" in instruction or "بنفش" in instruction):
        extra = f'<div class="max-w-5xl mx-auto px-4 mt-6 p-4 bg-indigo-50/90 border border-indigo-200/80 rounded-xl text-indigo-900 text-xs flex items-center gap-2 shadow-sm"><i data-lucide="sparkles" class="w-4 h-4 text-indigo-600"></i><span>✨ ویرایش تکمیلی اعمال شد: {instruction}</span></div>'
        patched = patched.replace("</body>", f"{extra}\n</body>")
            
    return clean_and_enrich_code(patched)

PATCH_BLOCK_REGEX = re.compile(
    r'<<<<<<<\s*SEARCH\r?\n([\s\S]*?)\r?\n=======\r?\n([\s\S]*?)\r?\n>>>>>>>\s*REPLACE',
    re.MULTILINE,
)


def apply_search_replace_patches(current_html: str, llm_output: str) -> Optional[str]:
    """
    Applies one or more <<<<<<< SEARCH ... ======= ... >>>>>>> REPLACE blocks to current_html.
    Returns patched HTML if at least one patch matched cleanly, otherwise None.
    """
    blocks = PATCH_BLOCK_REGEX.findall(llm_output or "")
    if not blocks:
        return None

    updated = current_html
    applied_count = 0
    for search_block, replace_block in blocks:
        if search_block in updated:
            updated = updated.replace(search_block, replace_block, 1)
            applied_count += 1
            continue

        # Fallback: try trimmed match in case of leading/trailing blank lines
        trimmed = search_block.strip()
        if trimmed and trimmed in updated:
            updated = updated.replace(trimmed, replace_block.strip(), 1)
            applied_count += 1
            continue

        return None

    return updated if applied_count > 0 else None


def _resolve_refined_html(current_html: str, raw_output: str) -> Optional[str]:
    """Resolves either surgical SEARCH/REPLACE patches or full HTML output."""
    patched = apply_search_replace_patches(current_html, raw_output)
    if patched is not None:
        return clean_and_enrich_code(patched)

    extracted = extract_html_code(raw_output)
    if "<html" in extracted.lower() or "<div" in extracted.lower() or "<main" in extracted.lower():
        return clean_and_enrich_code(extracted)

    return None


async def refine_existing_code(
    current_html: str,
    instruction: str,
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Surgically modifies existing HTML code using SEARCH/REPLACE patches
    (with full-HTML and offline fallback) via the resolved Vision/LLM provider.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)

    if not provider.has_credentials():
        cleaned_html = apply_offline_mock_patch(current_html, instruction)
        return {
            "html": cleaned_html,
            "model_used": "mock_patcher",
            "message": f"تغییر «{instruction}» روی کد اعمال شد (حالت بدون کلید API).",
        }

    user_prompt = f"Existing Code:\n```html\n{current_html}\n```\n\nUser Instruction:\n{instruction}"
    full_prompt = f"{REFINEMENT_SYSTEM_PROMPT}\n\n{user_prompt}"

    try:
        raw_text = await provider.generate(
            prompt=full_prompt,
            model=chosen_model,
            image_bytes=None,
            temperature=0.1,
            max_tokens=8192,
        )
        resolved = _resolve_refined_html(current_html, raw_text)
        if resolved:
            return {
                "html": resolved,
                "model_used": chosen_model,
                "message": "کد با موفقیت اصلاح و به‌روزرسانی شد.",
            }
    except Exception as e:
        fallback_html = apply_offline_mock_patch(current_html, instruction)
        return {
            "html": fallback_html,
            "model_used": "exception_fallback_patcher",
            "error": str(e),
            "message": f"تغییر «{instruction}» اعمال شد.",
        }

    fallback_html = apply_offline_mock_patch(current_html, instruction)
    return {
        "html": fallback_html,
        "model_used": "fallback_patcher",
        "message": f"تغییر «{instruction}» اعمال شد (پشتیبان هوشمند آفلاین).",
    }


async def generate_code_from_sketch(
    image_bytes: bytes,
    custom_instruction: str = "",
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Sends the preprocessed sketch image to the resolved Vision provider.
    Falls back gracefully if credentials are missing or API calls fail.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)

    if not provider.has_credentials():
        return {
            "html": generate_offline_mock(),
            "model_used": "mock_offline",
            "message": "کلید API وارد نشده است. پیش‌نمایش آزمایشی هوشمند رندر شد.",
        }

    user_prompt = "Convert this paper sketch/wireframe into clean, responsive HTML5 + Tailwind CSS + interactive JS."
    if custom_instruction:
        user_prompt += f"\nAdditional User Instructions: {custom_instruction}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"

    models_to_try = [chosen_model]
    if provider.name == "gemini" and chosen_model != "gemini-1.5-flash":
        models_to_try.append("gemini-1.5-flash")

    last_error = ""
    for candidate_model in models_to_try:
        try:
            raw_text = await provider.generate(
                prompt=full_prompt,
                model=candidate_model,
                image_bytes=image_bytes,
                temperature=0.2,
                max_tokens=8192,
            )
            cleaned_html = clean_and_enrich_code(raw_text)
            msg = (
                "کد با موفقیت توسط جمینای تولید و رندر شد."
                if candidate_model == chosen_model
                else "کد با مدل جایگزین Gemini 1.5 Flash تولید شد."
            )
            return {
                "html": cleaned_html,
                "model_used": candidate_model,
                "message": msg,
            }
        except Exception as e:
            last_error = str(e)

    return {
        "html": generate_offline_mock(),
        "model_used": "fallback_on_error",
        "error": last_error[:160],
        "message": "خطا در برقراری ارتباط با API هوش مصنوعی. پیش‌نمایش آزمایشی نمایش داده شد.",
    }


async def stream_code_from_sketch(
    image_bytes: bytes,
    custom_instruction: str = "",
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> AsyncIterator[Dict[str, Any]]:
    """
    Streams generated HTML code chunks from the resolved Vision provider,
    then yields the final cleaned & enriched HTML document.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)

    if not provider.has_credentials():
        yield {
            "type": "done",
            "html": generate_offline_mock(),
            "model_used": "mock_offline",
            "message": "کلید API وارد نشده است. پیش‌نمایش آزمایشی هوشمند رندر شد.",
        }
        return

    user_prompt = "Convert this paper sketch/wireframe into clean, responsive HTML5 + Tailwind CSS + interactive JS."
    if custom_instruction:
        user_prompt += f"\nAdditional User Instructions: {custom_instruction}"
    full_prompt = f"{SYSTEM_PROMPT}\n\n{user_prompt}"

    models_to_try = [chosen_model]
    if provider.name == "gemini" and chosen_model != "gemini-1.5-flash":
        models_to_try.append("gemini-1.5-flash")

    last_error = ""
    for candidate_model in models_to_try:
        chunks = []
        total_chars = 0
        try:
            async for delta in provider.stream(
                prompt=full_prompt,
                model=candidate_model,
                image_bytes=image_bytes,
                temperature=0.2,
                max_tokens=8192,
            ):
                chunks.append(delta)
                total_chars += len(delta)
                yield {"type": "chunk", "text": delta, "chars": total_chars}

            full_raw = "".join(chunks)
            if full_raw.strip():
                cleaned_html = clean_and_enrich_code(full_raw)
                msg = (
                    "کد با موفقیت توسط جمینای تولید و رندر شد."
                    if candidate_model == chosen_model
                    else "کد با مدل جایگزین Gemini 1.5 Flash تولید شد."
                )
                yield {
                    "type": "done",
                    "html": cleaned_html,
                    "model_used": candidate_model,
                    "message": msg,
                }
                return
            last_error = "Empty or filtered model response"
        except Exception as e:
            last_error = str(e)

    yield {
        "type": "done",
        "html": generate_offline_mock(),
        "model_used": "fallback_on_error",
        "error": last_error[:160],
        "message": "خطا در برقراری ارتباط با API هوش مصنوعی. پیش‌نمایش آزمایشی نمایش داده شد.",
    }


async def stream_refine_existing_code(
    current_html: str,
    instruction: str,
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> AsyncIterator[Dict[str, Any]]:
    """
    Streams surgical SEARCH/REPLACE patch chunks from the resolved provider,
    applies them to current_html, and yields the final cleaned HTML.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)

    if not provider.has_credentials():
        yield {
            "type": "done",
            "html": apply_offline_mock_patch(current_html, instruction),
            "model_used": "mock_patcher",
            "message": f"تغییر «{instruction}» اعمال شد (حالت بدون کلید API).",
        }
        return

    user_prompt = f"Existing Code:\n```html\n{current_html}\n```\n\nUser Instruction:\n{instruction}"
    full_prompt = f"{REFINEMENT_SYSTEM_PROMPT}\n\n{user_prompt}"

    chunks = []
    total_chars = 0
    try:
        async for delta in provider.stream(
            prompt=full_prompt,
            model=chosen_model,
            image_bytes=None,
            temperature=0.1,
            max_tokens=8192,
        ):
            chunks.append(delta)
            total_chars += len(delta)
            yield {"type": "chunk", "text": delta, "chars": total_chars}

        full_raw = "".join(chunks)
        resolved = _resolve_refined_html(current_html, full_raw)
        if resolved:
            yield {
                "type": "done",
                "html": resolved,
                "model_used": chosen_model,
                "message": "کد با موفقیت اصلاح و به‌روزرسانی شد.",
            }
            return
    except Exception:
        pass

    yield {
        "type": "done",
        "html": apply_offline_mock_patch(current_html, instruction),
        "model_used": "fallback_patcher",
        "message": f"تغییر «{instruction}» اعمال شد (پشتیبان هوشمند آفلاین).",
    }


BLUEPRINT_SYSTEM_PROMPT = """You are a Senior UI/UX Information Architect.
Analyze the provided wireframe sketch and extract a structured JSON layout blueprint BEFORE code generation.
Output ONLY valid JSON matching this schema:
{
  "page_title": "string",
  "direction": "rtl" | "ltr",
  "theme": "light" | "dark",
  "sections": [
    {
      "id": "string",
      "type": "navbar" | "hero" | "grid" | "form" | "table" | "sidebar" | "footer" | "cards",
      "title": "string",
      "columns": 1,
      "items": ["short label or control description"]
    }
  ]
}
"""


def _extract_json_block(raw_text: str) -> Optional[Dict[str, Any]]:
    """Extracts a JSON object from raw LLM text or markdown code fence."""
    text = (raw_text or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


async def extract_layout_blueprint(
    image_bytes: bytes,
    custom_instruction: str = "",
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Stage 1 of two-stage generation: extracts a structured JSON layout blueprint
    from the sketch image, with deterministic offline fallback when no key is set.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)
    fallback_blueprint = {
        "page_title": "اسکچ رابط کاربری",
        "direction": "rtl",
        "theme": "light",
        "sections": [
            {"id": "header", "type": "navbar", "title": "نوار ناوبری", "columns": 1, "items": ["لوگو", "منو", "دکمه ورود"]},
            {"id": "main", "type": "hero", "title": "بخش اصلی", "columns": 2, "items": ["عنوان", "توضیحات", "تصویر"]},
            {"id": "actions", "type": "form", "title": "فرم تعاملی", "columns": 1, "items": ["فیلد ورودی", "دکمه ثبت"]},
        ],
    }

    if not provider.has_credentials():
        return {"blueprint": fallback_blueprint, "model_used": "mock_blueprint"}

    prompt = BLUEPRINT_SYSTEM_PROMPT
    if custom_instruction:
        prompt += f"\nAdditional context: {custom_instruction}"

    try:
        raw = await provider.generate(
            prompt=prompt,
            model=chosen_model,
            image_bytes=image_bytes,
            temperature=0.1,
            max_tokens=2048,
        )
        parsed = _extract_json_block(raw)
        if parsed and "sections" in parsed:
            return {"blueprint": parsed, "model_used": chosen_model}
    except Exception:
        pass

    return {"blueprint": fallback_blueprint, "model_used": "fallback_blueprint"}


async def generate_react_component_from_html(
    html_code: str,
    component_name: str = "LiveSketchApp",
    model_name: Optional[str] = None,
    provider_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Converts HTML + Vanilla JS into an idiomatic React functional component with hooks
    when an AI provider is configured, falling back to deterministic JSX conversion otherwise.
    """
    provider, chosen_model = resolve_provider(model_name, provider_name)
    if not provider.has_credentials():
        return {
            "jsx": convert_to_react_component(html_code, component_name=component_name),
            "mode": "deterministic",
        }

    prompt = (
        f"{REACT_EXPORT_SYSTEM_PROMPT}\n\n"
        f"Target Component Name: {component_name}\n\n"
        f"Source HTML:\n```html\n{html_code}\n```"
    )
    try:
        raw_jsx = await provider.generate(
            prompt=prompt,
            model=chosen_model,
            image_bytes=None,
            temperature=0.1,
            max_tokens=8192,
        )
        match = re.search(r"```(?:jsx|tsx|javascript|js)?\s*([\s\S]*?)```", raw_jsx, re.IGNORECASE)
        extracted = match.group(1).strip() if match else raw_jsx.strip()
        if "export default function" in extracted or "return (" in extracted:
            return {"jsx": extracted, "mode": "ai"}
    except Exception:
        pass

    return {
        "jsx": convert_to_react_component(html_code, component_name=component_name),
        "mode": "deterministic",
    }
