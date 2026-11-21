#!/usr/bin/env bash
set -e

# Change to script directory
cd "$(dirname "$0")"

echo "=========================================================="
echo "🚀 راه‌اندازی استودیوی تبدیل اسکچ کاغذی به کد زنده (Sketch to Live Code AI)"
echo "=========================================================="

# Check if .venv exists
if [ ! -d ".venv" ]; then
    echo "📦 ساخت محیط مجازی Python..."
    python3 -m venv .venv
    ./.venv/bin/pip install --upgrade pip
    ./.venv/bin/pip install -r requirements.txt
fi

# Ensure samples exist
if [ ! -f "static/samples/sample_landing.png" ]; then
    echo "🎨 تولید نمونه‌های پیش‌فرض اسکچ..."
    ./.venv/bin/python generate_sample_sketches.py
fi

echo "🌐 سرور در حال اجراست روی: http://127.0.0.1:8000"
echo "برای بستن سرور کلیدهای CTRL+C را فشار دهید."
echo "=========================================================="

./.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --reload
