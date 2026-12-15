<div align="center">

<img src="docs/images/hero-banner.png" alt="بنر استودیوی تبدیل اتود به کد زنده" width="100%" />

<br />

# استودیوی تبدیل اتود و اسکچ به کد زنده (Sketch to Live Code AI)

**تبدیل اتودهای کاغذی، وایرفریم‌های تخته وایت‌برد و طرح‌های دیجیتال به وب‌سایت‌ها و اپلیکیشن‌های تعاملی و ریسپانسیو در چند ثانیه**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Vision_Pipeline-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![Gemini 2.0 Flash](https://img.shields.io/badge/Gemini_2.0-Flash_Vision-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-CDN-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/seyedWebpro/Sketch_To_Code_AI/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=CI)](https://github.com/seyedWebpro/Sketch_To_Code_AI/actions/workflows/ci.yml)

[**English**](README.md) · [**فارسی (Persian)**](README.fa.md) · [**معماری سیستم**](#معماری-سیستم) · [**راه‌اندازی سریع**](#راه‌اندازی-سریع) · [**مستندات API**](#مستندات-api) · [**مشارکت**](CONTRIBUTING.md)

</div>

---

## معرفی پروژه

**Sketch to Live Code AI** (نسخه `2.1.0`) یک استودیوی تمام‌عیار مبتنی بر بینایی ماشین و هوش مصنوعی مولد رابط کاربری است. کافیست دوربین وب‌کم را به سمت اسکچ کاغذی خود بگیرید، روی بوم نقاشی دیجیتال داخل مرورگر طراحی کنید، تصویر را با `Ctrl+V` پیست کنید یا فایل آن را آپلود نمایید. سیستم به‌صورت خودکار زاویه و پرسپکتیو کاغذ را اصلاح و سایه‌ها را حذف می‌کند، ساختار رابط کاربری را با مدل **Gemini 2.0 Flash** تحلیل می‌نماید و خروجی را همراه با **Tailwind CSS**، آیکون‌های **Lucide** و پشتیبانی کامل از **زبان فارسی (RTL + فونت وزیرمتن)** در یک محیط پیش‌نمایش ایزوله و تعاملی اجرا می‌کند.

<div align="center">
  <img src="tests/screenshots/playwright_e2e_verified.png" alt="محیط استودیوی دوپنله تبدیل اتود به کد زنده" width="95%" />
  <p><sub><i>استودیوی دوپنله زنده: بوم طراحی دیجیتال و خروجی بینایی ماشین OpenCV (سمت راست) در کنار پیش‌نمایش زنده و ریسپانسیو اپلیکیشن تولیدشده (سمت چپ).</i></sub></p>
</div>

---

## ویژگی‌های کلیدی

- **پردازش تصویر دوحالته با OpenCV (`core/camera.py`):**
  - **حالت کاغذ (`paper`):** تشخیص خودکار لبه‌های برگه با Canny و Contours، تصحیح پرسپکتیو چهارنقطه‌ای (`four_point_transform`)، حذف سایه دست با عملیات مورفولوژیک و تقویت کنتراست با فیلتر **CLAHE**.
  - **حالت دیجیتال تمیز (`digital`):** مسیر پردازش سریع و شفاف ویژه بوم طراحی دیجیتال، خروجی‌های فیگما و اسکرین‌شات‌ها.
  - **سنجش وضوح تصویر:** محاسبه امتیاز لاپلاسین (`compute_image_sharpness`) و هشدار خودکار تاری تصویر.
- **موتور بینایی Gemini و ویرایش جراحی کد (`core/vision_agent.py`):**
  - ترجمه قراردادهای استاندارد وایرفریمینگ (باکس ضربدر به تصویر Unsplash، کادر متنی به دکمه تعاملی، خطوط موازی به تیتر و پاراگراف، همبرگر منو به منوی موبایل).
  - **چت ویرایش تدریجی (`/api/refine`):** اعمال تغییرات دقیق روی کد موجود با دستور متنی بدون نیاز به اسکن مجدد تصویر، همراه با تاریخچه Undo.
  - **حالت دمو و آفلاین داخلی:** امکان تست کامل استودیو حتی پیش از وارد کردن کلید Gemini API.
- **پاکسازی هوشمند و پشتیبانی بومی فارسی (`core/code_cleaner.py`):**
  - تشخیص خودکار متون فارسی/عربی و تنظیم `dir="rtl"`، `lang="fa"` و فونت **Vazirmatn** (و برای متون انگلیسی `dir="ltr"` و فونت **Inter**).
  - تبدیل خودکار ویژگی‌های JSX به HTML5 معتبر، جایگزینی تصاویر شکسته و تزریق سیستم اعلان `showToast`.
  - **خروجی React JSX (`/api/export-react`):** تبدیل یک‌کلیکی کد تولیدشده به کامپوننت ماژولار React.
- **استودیوی دوپنله تعاملی (`templates/index.html`):**
  - ۴ روش ورودی: وب‌کم زنده (انتخاب دوربین، تایمر شمارش معکوس، کلید میانبر `Space`)، بوم طراحی دیجیتال، آپلود فایل و پیست از کلیپ‌بورد (`Ctrl+V`).
  - تغییر آنی ابعاد نمایشگر: دسکتاپ، تبلت (`768px`) و موبایل (`375px`).
  - ویرایشگر زنده کد با همگام‌سازی فوری iframe، دکمه Undo و ذخیره‌سازی ایزوله در `localStorage`.

---

## معماری سیستم

<div align="center">
  <img src="docs/images/architecture.svg" alt="نمودار معماری خط لوله تبدیل اسکچ به کد زنده" width="100%" />
</div>

### قراردادهای رسم وایرفریم

<div align="center">
  <img src="docs/images/wireframe-guide.svg" alt="راهنمای قراردادهای رسم وایرفریم" width="100%" />
</div>

---

## راه‌اندازی سریع

### روش اول: اجرای تک‌دستوری (macOS / Linux)

```bash
git clone https://github.com/seyedWebpro/Sketch_To_Code_AI.git
cd Sketch_To_Code_AI
./run.sh
```

اسکریپت `run.sh` به‌طور خودکار محیط مجازی `.venv` را می‌سازد، وابستگی‌ها را نصب می‌کند، نمونه‌های اولیه را در صورت نیاز تولید می‌نماید و سرور را روی **`http://127.0.0.1:8080`** بالا می‌آورد.

### روش دوم: اجرای دستی با محیط مجازی

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# (اختیاری) تنظیم کلید Gemini API
cp .env.example .env

uvicorn main:app --host 127.0.0.1 --port 8080 --reload
```

سپس مرورگر خود را به آدرس **`http://127.0.0.1:8080`** باز کنید.

### روش سوم: اجرا با Docker

```bash
docker build -t sketch-to-live-code-ai .
docker run --rm -p 8080:8080 -e GEMINI_API_KEY="your_key_here" sketch-to-live-code-ai
```

---

## مستندات API

مستندات تعاملی OpenAPI پس از اجرای سرور در آدرس **`http://127.0.0.1:8080/docs`** در دسترس است:

| متد | مسیر | توضیح |
| :--- | :--- | :--- |
| `GET` | `/` | نمایش رابط کاربری استودیوی دوپنله |
| `GET` | `/api/status` | وضعیت سرور، وجود کلید API و مدل پیش‌فرض |
| `POST` | `/api/save-key` | ذخیره کلید `GEMINI_API_KEY` در فایل `.env` |
| `GET` | `/api/default-preview` | دریافت پیش‌نمایش تعاملی حالت آفلاین |
| `POST` | `/api/convert` | دریافت تصویر (`file`, `instruction`, `model`, `mode`=`paper`\|`digital`) و تبدیل به کد زنده |
| `POST` | `/api/refine` | ویرایش جراحی کد فعلی بر اساس دستور متنی کاربر |
| `POST` | `/api/export-react` | تبدیل کد HTML به کامپوننت تابعی React JSX |
| `GET` | `/api/sample/{sample_name}` | اجرای اسکچ‌های نمونه (`landing`, `dashboard`, `form`) |

---

## اجرای تست‌ها

```bash
# ۱. تست‌های پایه خط لوله
./.venv/bin/python tests/test_pipeline.py

# ۲. تست‌های جامع بینایی ماشین، پاکسازی کد، همزمانی و FastAPI
./.venv/bin/python tests/test_comprehensive.py

# ۳. تست‌های سرتاسری مرورگر با Playwright
./.venv/bin/python tests/test_playwright_e2e.py
```

---

## مشارکت و مجوز

از مشارکت شما استقبال می‌کنیم! لطفاً پیش از ارسال Pull Request فایل‌های [CONTRIBUTING.md](CONTRIBUTING.md) و [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) را مطالعه کنید.

این پروژه تحت مجوز **MIT** منتشر شده است. برای جزئیات بیشتر فایل [LICENSE](LICENSE) را ببینید.
