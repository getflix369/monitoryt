#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "[1/3] إنشاء البيئة الافتراضية لبايثون..."
  python3 -m venv .venv
fi

source .venv/bin/activate

echo "[2/3] تثبيت الحزم المطلوبة..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

if [ -f ".env" ]; then
  set -a
  source .env
  set +a
fi

echo "[3/3] تشغيل التطبيق الهجين على الرابط: http://localhost:8080"
uvicorn app:app --host 0.0.0.0 --port 8080 --reload
