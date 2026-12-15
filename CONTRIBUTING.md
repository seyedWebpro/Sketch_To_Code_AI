# Contributing to Sketch to Live Code AI

Thank you for your interest in contributing! Whether you're improving the OpenCV paper-detection pipeline, enhancing RTL/LTR code cleaning, or adding studio UI features, we welcome your help.

## Development Setup

```bash
# 1. Fork & clone the repository
git clone https://github.com/<your-username>/Sketch_To_Code_AI.git
cd Sketch_To_Code_AI

# 2. Create a virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. Configure environment variables (optional — offline mock works without a key)
cp .env.example .env

# 4. Generate sample sketches (if not already present)
python generate_sample_sketches.py

# 5. Start the development server
uvicorn main:app --host 127.0.0.1 --port 8080 --reload
```

## Running Tests

Before opening a Pull Request, please ensure all unit and integration tests pass:

```bash
# Core pipeline smoke tests
./.venv/bin/python tests/test_pipeline.py

# Comprehensive CV, code-cleaner, and FastAPI endpoint tests
./.venv/bin/python tests/test_comprehensive.py
```

For browser End-to-End verification (requires Playwright & Chromium/Chrome):

```bash
./.venv/bin/python tests/test_playwright_e2e.py
```

## Code Standards

- **Modularity**: Keep Computer Vision (`core/camera.py`), Code Cleaning (`core/code_cleaner.py`), and LLM Vision (`core/vision_agent.py`) cleanly separated.
- **Resilience**: Handle degenerate image inputs, missing API keys, and malformed LLM outputs gracefully.
- **Bilingual Support**: Preserve automatic Persian/Arabic RTL (`dir="rtl"` + Vazirmatn) and English LTR (`dir="ltr"` + Inter) detection.
- **No Secrets**: Never commit `.env` files, API keys, or generated upload artifacts.

## Pull Request Process

1. Create a feature branch (`git checkout -b feat/your-feature`).
2. Keep commits focused and descriptive (Conventional Commits style: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`).
3. Update documentation (`README.md` / `README.fa.md`) if you add or change endpoints or configuration.
4. Fill out the Pull Request template completely.
