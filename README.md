<div align="center">

<img src="docs/images/hero-banner.png" alt="Sketch to Live Code AI Hero Banner" width="100%" />

<br />

# Sketch to Live Code AI

**Transform hand-drawn paper wireframes, whiteboard sketches, and digital drawings into live, interactive, responsive web applications in seconds.**

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Vision_Pipeline-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![Gemini 2.0 Flash](https://img.shields.io/badge/Gemini_2.0-Flash_Vision-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-CDN-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/seyedWebpro/Sketch_To_Code_AI/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=CI)](https://github.com/seyedWebpro/Sketch_To_Code_AI/actions/workflows/ci.yml)

[**English**](README.md) · [**فارسی (Persian)**](README.fa.md) · [**Architecture**](#architecture) · [**Quick Start**](#quick-start) · [**API Reference**](#api-reference) · [**Contributing**](CONTRIBUTING.md)

</div>

---

## Overview

**Sketch to Live Code AI** (`v2.1.0`) is a full-stack computer vision and generative UI studio. Point your webcam at a pen-and-paper wireframe, sketch directly on the built-in digital canvas, paste a screenshot with `Ctrl+V`, or upload an image — the system automatically rectifies perspective, removes shadows, interprets UI semantics with **Gemini 2.0 Flash**, injects responsive **Tailwind CSS**, **Lucide Icons**, and **RTL/LTR typography**, and renders a live interactive application inside a sandboxed dual-pane studio.

<div align="center">
  <img src="tests/screenshots/playwright_e2e_verified.png" alt="Sketch to Live Code AI Dual-Pane Studio" width="95%" />
  <p><sub><i>Live Dual-Pane Studio: In-browser Digital Canvas &amp; OpenCV Telemetry (right) paired with an isolated, responsive live web app preview (left).</i></sub></p>
</div>

---

## Key Capabilities

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>1. Dual-Mode Computer Vision (<code>core/camera.py</code>)</h3>
      <ul>
        <li><strong>Paper Mode:</strong> Canny edge &amp; contour detection, 4-point perspective warping (<code>four_point_transform</code>), morphological shadow removal, and <strong>CLAHE</strong> contrast enhancement.</li>
        <li><strong>Digital Clean Mode:</strong> Fast-path pipeline (<code>mode="digital"</code>) tailored for crisp digital canvases, Figma exports, and clipboard screenshots.</li>
        <li><strong>Quality Telemetry:</strong> Real-time Laplacian sharpness scoring (<code>compute_image_sharpness</code>) and automatic blur detection.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>2. Gemini Vision &amp; Surgical Refinement (<code>core/vision_agent.py</code>)</h3>
      <ul>
        <li><strong>Wireframe Semantics:</strong> Converts boxes, cross-hatched image placeholders, pill buttons, horizontal text lines, and hamburger icons into clean semantic HTML5 &amp; Vanilla JS.</li>
        <li><strong>Iterative Chat Refinement:</strong> Apply targeted changes via natural language (<code>/api/refine</code>) without rescanning the image.</li>
        <li><strong>Offline Interactive Mock:</strong> Built-in demo mode works out of the box even before configuring a Gemini API key.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>3. Intelligent Code Cleaner &amp; Bilingual RTL/LTR (<code>core/code_cleaner.py</code>)</h3>
      <ul>
        <li><strong>Auto RTL/LTR Detection:</strong> Scans for Persian/Arabic script and automatically configures <code>dir="rtl"</code>, <code>lang="fa"</code>, and <strong>Vazirmatn</strong> (or <code>dir="ltr"</code> + <strong>Inter</strong> for English).</li>
        <li><strong>Self-Healing Output:</strong> Sanitizes JSX attributes (<code>className</code> → <code>class</code>), repairs placeholder <code>&lt;img&gt;</code> URLs with curated Unsplash assets, and injects an interactive <code>showToast</code> helper.</li>
        <li><strong>React JSX Export:</strong> One-click conversion to modular React functional components (<code>/api/export-react</code>).</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>4. Interactive Dual-Pane Studio (<code>templates/index.html</code>)</h3>
      <ul>
        <li><strong>4 Input Channels:</strong> Live Webcam (camera selector, countdown timer, <code>Space</code> shortcut), In-Browser Digital Canvas, Drag-and-Drop Upload, and <code>Ctrl+V</code> Clipboard Paste.</li>
        <li><strong>Responsive Viewport Switcher:</strong> Preview generated apps in Desktop, Tablet (<code>768px</code>), and Mobile (<code>375px</code>) frames.</li>
        <li><strong>Live Code Editor &amp; Persistence:</strong> Edit generated HTML with instant iframe sync, undo history, and isolated <code>localStorage</code> persistence.</li>
      </ul>
    </td>
  </tr>
</table>

---

## Architecture

<div align="center">
  <img src="docs/images/architecture.svg" alt="Sketch to Live Code AI Architecture Pipeline" width="100%" />
</div>

### Wireframe Drawing Conventions

<div align="center">
  <img src="docs/images/wireframe-guide.svg" alt="Wireframe Sketch Recognition Conventions" width="100%" />
</div>

### Built-in Sample Sketches

Three pre-packaged wireframe samples are included in `static/samples/` and accessible directly from the studio or `GET /api/sample/{name}`:

| Landing Page (`landing`) | Analytics Dashboard (`dashboard`) | Interactive Form (`form`) |
| :---: | :---: | :---: |
| <img src="static/samples/sample_landing.png" alt="Sample Landing Sketch" width="260" /> | <img src="static/samples/sample_dashboard.png" alt="Sample Dashboard Sketch" width="260" /> | <img src="static/samples/sample_form.png" alt="Sample Form Sketch" width="260" /> |

---

## Quick Start

### Option 1: One-Command Launch (macOS / Linux)

```bash
git clone https://github.com/seyedWebpro/Sketch_To_Code_AI.git
cd Sketch_To_Code_AI
./run.sh
```

`run.sh` automatically creates `.venv`, installs dependencies, generates sample sketches if missing, and starts Uvicorn on **`http://127.0.0.1:8080`**.

### Option 2: Manual Virtual Environment

```bash
# 1. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 3. (Optional) Configure Gemini API key
cp .env.example .env
# Edit .env and set GEMINI_API_KEY=... (or configure it inside the Studio UI)

# 4. Run the FastAPI server
uvicorn main:app --host 127.0.0.1 --port 8080 --reload
```

Open **`http://127.0.0.1:8080`** in your browser.

### Option 3: Docker

```bash
docker build -t sketch-to-live-code-ai .
docker run --rm -p 8080:8080 -e GEMINI_API_KEY="your_key_here" sketch-to-live-code-ai
```

---

## Configuration

Copy `.env.example` to `.env` or set environment variables directly:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | `""` | Google Gemini API key ([Get key](https://aistudio.google.com/apikey)). Leave empty for Offline Mock mode. |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Vision & code-refinement model identifier. |
| `HOST` | `127.0.0.1` | FastAPI server bind host. |
| `PORT` | `8080` | FastAPI server bind port. |

> [!TIP]
> You can also enter and persist your `GEMINI_API_KEY` directly from the Studio top bar (`POST /api/save-key`).

---

## API Reference

FastAPI exposes interactive OpenAPI docs at **`http://127.0.0.1:8080/docs`**.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Renders the dual-pane Studio UI (`templates/index.html`). |
| `GET` | `/api/status` | Returns server status, `has_key` boolean, and `default_model`. |
| `POST` | `/api/save-key` | Validates and saves `GEMINI_API_KEY` to `.env`. |
| `GET` | `/api/default-preview` | Returns the offline interactive mock HTML preview. |
| `POST` | `/api/convert` | Multipart upload (`file`, `instruction`, `model`, `mode`=`paper`\|`digital`) → OpenCV + Gemini → enriched HTML + telemetry. |
| `POST` | `/api/refine` | Surgically updates `current_html` based on a natural-language `instruction`. |
| `POST` | `/api/export-react` | Converts generated HTML into a modular React JSX functional component. |
| `GET` | `/api/sample/{sample_name}` | Processes built-in `landing`, `dashboard`, or `form` sample sketches. |
| `GET` / `POST` | `/api/app-config`, `/api/auth/*` | Built-in mock endpoints (`login-otp`, `verify-otp`, `auth/me`) for live prototype testing. |

---

## Testing & Verification

Run the automated test suites to verify OpenCV processing, code cleaning, API endpoints, and browser E2E behavior:

```bash
# 1. Core pipeline smoke tests (CV, RTL/LTR, offline mock, FastAPI endpoints)
./.venv/bin/python tests/test_pipeline.py

# 2. Comprehensive unit, edge-case, concurrency & API test suite
./.venv/bin/python tests/test_comprehensive.py

# 3. Playwright End-to-End browser suite (requires Chrome/Playwright)
./.venv/bin/python tests/test_playwright_e2e.py
```

Additional evaluation harnesses in `tests/`:
- `tests/test_20_sketches_evaluation.py` — 20-sketch multi-layout evaluation harness.
- `tests/test_playwright_20_sites.py` — Browser verification across 20 generated sites.

---

## Project Structure

```text
Sketch_To_Code_AI/
├── .github/
│   ├── ISSUE_TEMPLATE/         # Structured bug & feature templates
│   ├── workflows/ci.yml        # GitHub Actions CI (Python 3.9 / 3.11 / 3.12)
│   ├── dependabot.yml          # Automated dependency updates
│   └── PULL_REQUEST_TEMPLATE.md
├── core/
│   ├── camera.py               # OpenCV perspective warp, CLAHE, Digital Clean Mode, sharpness
│   ├── code_cleaner.py         # RTL/LTR typography, JSX sanitizer, Unsplash healing, React export
│   └── vision_agent.py         # Gemini 2.0 Flash vision prompts, surgical refinement, offline mock
├── docs/images/                # Hero banner, SVG architecture diagram, wireframe legend
├── static/
│   ├── css/style.css           # Studio dark-mode styling
│   ├── js/main.js              # Webcam, digital canvas, clipboard paste, iframe sandbox controller
│   └── samples/                # Built-in sample sketches (landing, dashboard, form)
├── templates/
│   └── index.html              # Dual-pane Studio UI
├── tests/
│   ├── test_pipeline.py        # Core pipeline smoke tests
│   ├── test_comprehensive.py   # Comprehensive CV, cleaner, concurrency & API tests
│   ├── test_playwright_e2e.py  # Chrome E2E test suite
│   ├── test_20_sketches_evaluation.py
│   └── test_playwright_20_sites.py
├── config.py                   # Environment & API key management
├── main.py                     # FastAPI application & endpoints
├── generate_sample_sketches.py # Programmatic sample sketch generator
├── Dockerfile                  # Production container image
├── run.sh                      # One-command local launcher
├── requirements.txt            # Python dependencies
├── .env.example                # Safe environment template
├── CHANGELOG.md                # Release history
├── CONTRIBUTING.md             # Contribution guide
├── SECURITY.md                 # Security & vulnerability policy
└── LICENSE                     # MIT License
```

---

## Contributing & License

Contributions are warmly welcomed! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) before submitting a Pull Request.

Distributed under the **MIT License**. See [LICENSE](LICENSE) for more information.
