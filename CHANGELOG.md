# Changelog

All notable changes to **Sketch to Live Code AI** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [2.1.0] - 2026-12-16

### Added
- **In-Browser Digital Canvas**: Freehand drawing, shapes, stroke sizes, undo, and clear tools directly in the studio.
- **Clipboard Paste (`Ctrl+V` / `Cmd+V`)**: Instant wireframe pasting from clipboard.
- **Digital Clean Mode (`mode="digital"`)**: Fast-path OpenCV preprocessing tailored for crisp digital canvases, Figma exports, and screenshots.
- **20-Sketch Evaluation Harness**: Added `tests/test_20_sketches_evaluation.py` and `tests/test_playwright_20_sites.py` for real-world multi-layout verification.
- **Open-Source & CI/CD Standards**: Added GitHub Actions CI, issue/PR templates, `LICENSE` (MIT), `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.env.example`, `Dockerfile`, and bilingual `README.md` / `README.fa.md`.

### Changed
- Synchronized API response schemas across `/api/convert`, `/api/refine`, and `/api/sample/{sample_name}`.
- Expanded unit/comprehensive test suite and Playwright E2E suite.

### Fixed
- Hardened OpenCV four-point perspective transform against collinear/degenerate coordinates and zero-variance images.
- Added resilient Gemini safety/response parsing (`extract_gemini_text_safely`) and clean `HTTPException` propagation.
- Added manual code editor undo support.

## [2.0.0] - 2026-11-21

### Added
- **Camera Selector & Countdown Timer**: Multi-camera selection and timed shutter capture.
- **Laplacian Sharpness Scoring**: Real-time blur detection (`sharpness_score`, `is_blurry`) in the OpenCV pipeline.
- **Iterative Refinement Chat (`/api/refine`)**: Surgical code patching via natural language instructions with undo history.
- **Isolated `localStorage` Persistence**: Preserves generated apps across reloads with one-click reset.
- **Mock Prototype Endpoints**: `/api/app-config`, `/api/auth/login-otp`, `/api/auth/verify-otp`, `/api/auth/me` for interactive form prototypes.
- **Playwright E2E Suite**: Automated Chrome browser verification (`tests/test_playwright_e2e.py`) and JSX void-tag sanitization.

### Changed
- Migrated default server port from `8000` to `8080` to avoid conflicts with local Docker containers.
