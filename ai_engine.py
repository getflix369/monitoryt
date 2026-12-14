# -*- coding: utf-8 -*-
"""
محرك التحليل الهجين (Hybrid AI Engine):
يدعم 3 أوضاع تشغيل قابلة للتبديل مباشرة من الواجهة:
1. gemini  : عبر Google Gemini API (توصية لأعلى دقة في الدارجة المغربية والنصوص الطويلة)
2. ollama  : محلياً 100% عبر خادم Ollama (بدون إرسال بيانات خارجية)
3. manual  : بدون أي API — يولّد البرومبت المعبّأ جاهزاً للنسخ واللصق في أي ذكاء اصطناعي
"""
import os
import json
import re
import urllib.request
import urllib.error
from prompts import MASTER_PROMPT_DOC1, MASTER_PROMPT_DOC2


def _extract_json_block(raw_text: str) -> dict:
    """استخراج كائن JSON صالح حتى لو أضاف النموذج علامات Markdown."""
    text = raw_text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.S)
    if m:
        text = m.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


def build_user_payload_doc1(date_badge: str, articles: list, videos: list) -> str:
    payload = {
        "date_badge": date_badge,
        "press_articles": [
            {
                "source": a.get("source", ""),
                "title": a.get("title", ""),
                "url": a.get("url", ""),
                "published": a.get("published", ""),
                "image_file": a.get("image_file", ""),
                "text": a.get("summary", ""),
            }
            for a in articles
        ],
        "active_youtube_videos": [
            {
                "channel_name": v.get("channel_name", ""),
                "title": v.get("title", ""),
                "url": v.get("url", ""),
                "published_iso": v.get("published_iso", ""),
                "thumbnail_file": v.get("thumbnail_file", ""),
                "transcript_excerpt": (v.get("transcript", "") or "")[:12000],
            }
            for v in videos
        ],
    }
    return (
        f"تاريخ النشرة: {date_badge}\n"
        f"المعطيات المستقطبة للرصد الشامل (JSON):\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def build_user_payload_doc2(date_badge: str, videos: list) -> str:
    payload = {
        "date_badge": date_badge,
        "active_youtube_videos": [
            {
                "channel_name": v.get("channel_name", ""),
                "title": v.get("title", ""),
                "url": v.get("url", ""),
                "published_iso": v.get("published_iso", ""),
                "thumbnail_file": v.get("thumbnail_file", ""),
                "transcript": (v.get("transcript", "") or "")[:45000],
            }
            for v in videos
        ],
    }
    return (
        f"تاريخ المواكبة: {date_badge}\n"
        f"الحلقات النشطة وتفريغاتها الصوتية (JSON):\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def call_gemini_api(system_prompt: str, user_content: str, api_key: str, model: str = "gemini-3.8-flash") -> dict:
    """استدعاء مباشر لـ Gemini REST API مع فرض مخرجات JSON مهيكلة."""
    key = (api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
    if not key:
        raise ValueError("مفتاح GEMINI_API_KEY غير متوفر. أدخله في الإعدادات أو بدّل إلى الوضع المحلي/اليدوي.")

    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={key}"
    )
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_content}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        err_body = err.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API HTTP {err.code} ({model}): {err_body}") from err

    candidates = res_json.get("candidates", [])
    if not candidates:
        raise RuntimeError(f"لم يُرجع Gemini أي استجابة صالحة: {res_json}")
    text = candidates[0]["content"]["parts"][0]["text"]
    return _extract_json_block(text)


def call_ollama_local(
    system_prompt: str,
    user_content: str,
    ollama_url: str = "http://localhost:11434",
    model: str = "qwen2.5:14b",
) -> dict:
    """استدعاء محلي 100% لنموذج يعمل على Ollama مع فرض صيغة JSON."""
    base = (ollama_url or os.environ.get("OLLAMA_URL", "http://localhost:11434")).rstrip("/")
    endpoint = f"{base}/api/chat"
    body = {
        "model": model or os.environ.get("OLLAMA_MODEL", "qwen2.5:14b"),
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2, "num_ctx": 32768},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        res_json = json.loads(resp.read().decode("utf-8"))

    text = res_json.get("message", {}).get("content", "")
    if not text:
        raise RuntimeError(f"استجابة Ollama فارغة: {res_json}")
    return _extract_json_block(text)


def run_hybrid_analysis(
    mode: str,
    date_badge: str,
    articles: list,
    videos: list,
    api_key: str = "",
    gemini_model: str = "gemini-3.8-flash",
    ollama_url: str = "http://localhost:11434",
    ollama_model: str = "qwen2.5:14b",
) -> dict:
    """تشغيل التحليل وفق الوضع المختار (gemini | ollama | manual)."""
    u1 = build_user_payload_doc1(date_badge, articles, videos)
    u2 = build_user_payload_doc2(date_badge, videos)

    if mode == "manual":
        return {
            "mode": "manual",
            "doc1_prompt_ready": f"{MASTER_PROMPT_DOC1}\n\n---\n{u1}",
            "doc2_prompt_ready": f"{MASTER_PROMPT_DOC2}\n\n---\n{u2}",
            "doc1_sections": [],
            "doc2_videos": [],
        }

    if mode == "gemini":
        d1 = call_gemini_api(MASTER_PROMPT_DOC1, u1, api_key=api_key, model=gemini_model) if (articles or videos) else {"doc1_sections": []}
        d2 = call_gemini_api(MASTER_PROMPT_DOC2, u2, api_key=api_key, model=gemini_model) if videos else {"doc2_videos": []}
        return {
            "mode": "gemini",
            "doc1_sections": d1.get("doc1_sections", []),
            "doc2_videos": d2.get("doc2_videos", []),
        }

    if mode == "ollama":
        d1 = call_ollama_local(MASTER_PROMPT_DOC1, u1, ollama_url=ollama_url, model=ollama_model) if (articles or videos) else {"doc1_sections": []}
        d2 = call_ollama_local(MASTER_PROMPT_DOC2, u2, ollama_url=ollama_url, model=ollama_model) if videos else {"doc2_videos": []}
        return {
            "mode": "ollama",
            "doc1_sections": d1.get("doc1_sections", []),
            "doc2_videos": d2.get("doc2_videos", []),
        }

    raise ValueError(f"وضع غير معروف: {mode}")
