# استودیوی تبدیل اتود و اسکچ کاغذی به نرم‌افزار زنده (Sketch to Live Code AI)

> **عنوان پروژه:** دستیار هوشمند تبدیل اتودها و وایرفریم‌های دستی روی کاغذ به کد فرانت‌اند تعاملی و وب‌سایت زنده  
> **پوشه پروژه:** `Sketch_To_Code_AI`  
> **موقعیت در نقشه راه:** پروژه پرچمدار وایرال سوشیال مدیا (Top-of-Funnel Viral Magnet)

---

## ۱. ویژگی‌ها و نوآوری‌های کلیدی پیاده‌سازی شده

1. **بینایی ماشین پیشرفته با OpenCV (`core/camera.py`):**
   * تشخیص خودکار کادر برگه کاغذ سفید در کادر وب‌کم با الگوریتم‌های Canny و Contours.
   * تصحیح پرسپکتیو و زاویه کاغذ با تبدیل تصویر چهارنقطه‌ای (`four_point_transform`) به نمای تخت روبه‌رو.
   * فیلتر اختصاصی **CLAHE** (تقویت کنتراست تطبیقی) جهت حذف سایه دست و روشن‌سازی پس‌زمینه و برجسته‌سازی خطوط ماژیک/مداد.

2. **پشتیبانی کامل از زبان فارسی و راست‌چین (`core/code_cleaner.py`):**
   * اسکن متن‌ها با ریجکس فارسی و عربی.
   * تنظیم خودکار صفت `dir="rtl"` و `lang="fa"`.
   * تزریق فونت استاندارد و زیبای **Vazirmatn** از گوگل فونت.
   * تزریق آنی کتابخانه‌های **Tailwind CSS CDN** و **Lucide Icons**.
   * ایجاد سیستم تعاملی Toast (`showToast`) برای تست درجا و جلوگیری از رفرش ناخواسته فرم‌ها.

3. **موتور بینایی و مهندسی پرامپت Gemini (`core/vision_agent.py`):**
   * ترجمه قراردادهای استاندارد وایرفریمینگ:
     * مستطیل با ضربدر $\rightarrow$ تصویر باکیفیت مرتبط Unsplash.
     * کادر مستطیلی با متن $\rightarrow$ دکمه تعاملی با افکت‌های Hover.
     * خطوط موازی $\rightarrow$ تیترها و پاراگراف‌ها با لحن مدرن.
     * اینپوت‌های متنی $\rightarrow$ فرم‌های کارآمد همراه با اعتبارسنجی.
   * حالت آفلاین/دمو داخلی برای تست سیستم حتی پیش از وارد کردن کلید API.

4. **داشبورد دو پنله مدرن (`templates/index.html`):**
   * پنل راست: پیش‌نمایش نرم‌افزار زنده درون `<iframe>` ایزوله با دکمه‌های کپی کد، دانلود HTML، باز کردن در پنجره جدید، و سوییچ سایز نمایشگر (دسکتاپ، تبلت ۷۶۸، موبایل ۳۷۵).
   * پنل چپ: تصویر زنده وب‌کم با راهنمای کادر کاغذ، امکان بارگذاری تصویر، کشو مشاهده خروجی OpenCV، و انتخاب اتودهای نمونه.
   * کلید میانبر **Space** برای ثبت و تبدیل اتود.

---

## ۲. ساختار دایرکتوری و فایل‌ها

```
Sketch_To_Code_AI/
├── README.md                               # مستند راهنمای پروژه
├── COMPREHENSIVE_RESEARCH_AND_COMPETITORS.md # گزارش پژوهشی ۳۶۰ درجه بازار، رقبا و مقالات
├── run.sh                                  # اسکریپت اجرای خودکار ۱-کلیکی
├── requirements.txt                        # وابستگی‌های استاندارد پایتون
├── config.py                               # تنظیمات سرور و مدیریت کلید Gemini API
├── main.py                                 # وب‌سرور FastAPI و اندپوئینت‌های API
├── core/
│   ├── __init__.py
│   ├── camera.py                           # پردازش تصویر OpenCV و تصحیح پرسپکتیو
│   ├── code_cleaner.py                     # پاکسازی، RTL، فونت وزیرمتن و تزریق کتابخانه‌ها
│   └── vision_agent.py                     # پرامپت هوش مصنوعی Gemini 2.0 Flash
├── templates/
│   └── index.html                          # رابط کاربری استودیو
├── static/
│   ├── css/style.css                       # استایل‌های دارک‌مود مینیمال
│   ├── js/main.js                          # جاوااسکریپت کلاینت، وب‌کم و کنترل سندباکس
│   └── samples/                            # اسکچ‌های نمونه (Landing, Dashboard, Form)
├── uploads/                                # تصاویر خام و پردازش‌شده ثبت‌شده
└── tests/
    └── test_pipeline.py                    # آزمون‌های خودکار کل خط لوله (۱۰۰٪ پاس شده)
```

---

## ۳. نحوه راه‌اندازی و استفاده

### روش اول: اجرای تک‌دستوری (سریع‌ترین حالت)
```bash
./run.sh
```

### روش دوم: اجرای دستی با محیط مجازی
```bash
# ۱. فعال‌سازی محیط مجازی
source .venv/bin/activate

# ۲. اجرای سرور توسعه
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
سپس مرورگر خود را باز کرده و به آدرس زیر مراجعه فرمایید:
👉 **`http://127.0.0.1:8000`**

---

## ۴. اجرای آزمون‌های صحت‌سنجی و تست‌های E2E

### ۱. اجرای آزمون‌های جامع الگوریتمی و API (۱۰ مرحله‌ای):
```bash
./.venv/bin/python tests/test_comprehensive.py
```
خروجی مورد انتظار:
```
✓ CV Test 1: Rotated paper detection and warping passed
✓ CV Test 2: Full-frame paper processing passed
✓ CV Test 3: Morphological shadow removal and CLAHE passed
✓ CV Test 4: Format flexibility and error resilience passed
✓ Code Cleaner Test 1: JSX attribute sanitization passed
✓ Code Cleaner Test 2: Image placeholder healing passed
✓ Code Cleaner Test 3: React JSX component export passed
✓ Code Cleaner Test 4: RTL/LTR typography injection passed
✓ FastAPI Test: All 8 API endpoints & error paths verified
✓ Storage Test: Automatic LRU file pruning passed
🎉 ALL 10 TEST PHASES PASSED WITH ZERO ERRORS!
```

### ۲. اجرای تست‌های سرتاسری End-to-End با Playwright در مرورگر واقعی Chrome:
```bash
./.venv/bin/python tests/test_playwright_e2e.py
```
خروجی مورد انتظار:
```
🎭 STARTING PLAYWRIGHT E2E TEST SUITE...
▶ Test 1: Navigating to studio & checking initial layout... (✓)
▶ Test 2: Testing responsive viewport sizing (Mobile/Tablet/Desktop)... (✓)
▶ Test 3: Testing Code Editor & React JSX conversion... (✓)
▶ Test 4: Testing live in-editor code modification & iframe sync... (✓)
▶ Test 5: Testing Sample Sketches gallery & conversion... (✓)
▶ Test 6: Testing OpenCV inspection lightbox modal... (✓)
▶ Test 7: Testing API key configuration modal & persistence... (✓)
🎉 ALL 7 PLAYWRIGHT E2E TESTS COMPLETED WITH 100% SUCCESS!
```
