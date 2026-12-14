# -*- coding: utf-8 -*-
"""
التطبيق الهجين للرصد والمواكبة الإعلامية الشاملة وقنوات يوتيوب
المجلس الأعلى للسلطة القضائية — خلية الرصد والمواكبة الإعلامية (شعبة التواصل)
"""
import os
import json
import datetime
from typing import List, Optional, Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from prompts import MONITORED_YOUTUBE_CHANNELS, PRESS_RSS_FEEDS
from scraper import fetch_youtube_recent, fetch_press_recent, fetch_custom_article
from ai_engine import run_hybrid_analysis
from generator import generate_reports

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKDIR = os.path.join(BASE_DIR, "workdir")
IMAGES_DIR = os.path.join(WORKDIR, "images")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
STATIC_DIR = os.path.join(BASE_DIR, "static")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data", "demo_payload.json")

os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

app = FastAPI(
    title="الراصد المؤسساتي الهجين — خلية الرصد والمواكبة الإعلامية",
    version="1.0.0",
)

if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class FetchRequest(BaseModel):
    hours: int = 24
    filter_justice: bool = True
    custom_urls: List[str] = []


class AnalyzeRequest(BaseModel):
    mode: str = "gemini"  # gemini | ollama | manual
    date_badge: str = "بتاريخ 14 دجنبر 2026"
    articles: List[dict] = []
    videos: List[dict] = []
    api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:14b"


class GenerateRequest(BaseModel):
    date_badge: str
    date_slug: Optional[str] = None
    doc1_sections: List[Any] = []
    doc2_videos: List[Any] = []


@app.get("/", response_class=HTMLResponse)
def home():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        return "<h1>CSPJ Hybrid Monitoring App</h1>"
    with open(index_path, "r", encoding="utf-8") as f:
        return f.read()


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "gemini_env_configured": bool(os.environ.get("GEMINI_API_KEY")),
        "ollama_url_default": os.environ.get("OLLAMA_URL", "http://localhost:11434"),
        "ollama_model_default": os.environ.get("OLLAMA_MODEL", "qwen2.5:14b"),
        "channels_count": len(MONITORED_YOUTUBE_CHANNELS),
        "press_feeds_count": len(PRESS_RSS_FEEDS),
    }


@app.get("/api/config")
def get_config():
    return {
        "channels": MONITORED_YOUTUBE_CHANNELS,
        "press_feeds": PRESS_RSS_FEEDS,
    }


@app.get("/api/demo")
def get_demo_payload():
    if not os.path.exists(SAMPLE_PATH):
        raise HTTPException(status_code=404, detail="ملف البيانات التجريبية غير موجود.")
    with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@app.post("/api/fetch")
def api_fetch(req: FetchRequest):
    articles = fetch_press_recent(
        hours=req.hours, images_dir=IMAGES_DIR, filter_justice=req.filter_justice
    )
    for url in req.custom_urls:
        u = url.strip()
        if u:
            try:
                articles.insert(0, fetch_custom_article(u, images_dir=IMAGES_DIR))
            except Exception as exc:
                articles.insert(0, {"source": "خطأ في الجلب", "title": u, "url": u, "summary": str(exc)})
    videos = fetch_youtube_recent(hours=req.hours, images_dir=IMAGES_DIR)
    return {
        "articles_count": len(articles),
        "videos_count": len(videos),
        "articles": articles,
        "videos": videos,
    }


@app.post("/api/analyze")
def api_analyze(req: AnalyzeRequest):
    try:
        return run_hybrid_analysis(
            mode=req.mode,
            date_badge=req.date_badge,
            articles=req.articles,
            videos=req.videos,
            api_key=req.api_key,
            gemini_model=req.gemini_model,
            ollama_url=req.ollama_url,
            ollama_model=req.ollama_model,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/generate")
def api_generate(req: GenerateRequest):
    slug = req.date_slug or datetime.date.today().isoformat()
    try:
        files = generate_reports(
            date_badge=req.date_badge,
            date_slug=slug,
            doc1_sections=req.doc1_sections,
            doc2_videos=req.doc2_videos,
            images_dir=IMAGES_DIR,
            output_dir=OUTPUTS_DIR,
        )
        return {"status": "success", "files": files}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/archive")
def api_archive():
    files = []
    for fn in sorted(os.listdir(OUTPUTS_DIR), reverse=True):
        if fn.endswith((".pdf", ".docx")):
            p = os.path.join(OUTPUTS_DIR, fn)
            files.append({
                "filename": fn,
                "size_kb": round(os.path.getsize(p) / 1024, 1),
                "download_url": f"/api/download/{fn}",
            })
    return {"files": files}


@app.get("/api/download/{filename}")
def api_download(filename: str):
    safe = os.path.basename(filename)
    path = os.path.join(OUTPUTS_DIR, safe)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="الملف غير موجود.")
    return FileResponse(path, filename=safe)
