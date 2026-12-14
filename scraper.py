# -*- coding: utf-8 -*-
"""
وحدة الاستقطاب الآلي للصحافة المغربية وقنوات يوتيوب السبع وتحميل الصور الأصلية.
تعمل بالكامل محلياً دون الحاجة لأي API مدفوع.
"""
import os
import re
import hashlib
import datetime
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from prompts import MONITORED_YOUTUBE_CHANNELS, PRESS_RSS_FEEDS, JUSTICE_KEYWORDS

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def _http_get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def download_image(url: str, images_dir: str, prefix: str = "img") -> str:
    """تحميل صورة أصلية من رابط المقال أو يوتيوب وإرجاع اسم الملف المحلي."""
    if not url:
        return ""
    os.makedirs(images_dir, exist_ok=True)
    digest = hashlib.md5(url.encode("utf-8")).hexdigest()[:10]
    ext = ".jpg"
    lower = url.lower().split("?")[0]
    if lower.endswith(".png"):
        ext = ".png"
    elif lower.endswith(".jpeg"):
        ext = ".jpg"
    elif lower.endswith(".webp"):
        ext = ".webp"
    fname = f"{prefix}_{digest}{ext}"
    dest = os.path.join(images_dir, fname)
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return fname
    try:
        data = _http_get(url, timeout=20)
        if len(data) < 500:
            return ""
        with open(dest, "wb") as f:
            f.write(data)
        return fname
    except Exception:
        return ""


def fetch_youtube_recent(hours: int = 24, images_dir: str = "workdir/images") -> list:
    """فحص القنوات السبع عبر خلاصات يوتيوب الرسمية واستخراج الحلقات الجديدة مع التفريغ الصوتي."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
    results = []

    for ch in MONITORED_YOUTUBE_CHANNELS:
        feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={ch['channel_id']}"
        try:
            xml_bytes = _http_get(feed_url, timeout=15)
            root = ET.fromstring(xml_bytes)
        except Exception as exc:
            print(f"[WARN] YouTube RSS error for {ch['name']}: {exc}")
            continue

        for entry in root.findall("a:entry", ns):
            pub_str = entry.findtext("a:published", default="", namespaces=ns)
            if not pub_str:
                continue
            try:
                pub_dt = datetime.datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
            except ValueError:
                continue
            if pub_dt < cutoff:
                continue

            vid = entry.findtext("yt:videoId", default="", namespaces=ns)
            title = entry.findtext("a:title", default="", namespaces=ns).strip()
            watch_url = f"https://www.youtube.com/watch?v={vid}"
            thumb_url = f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"
            thumb_file = download_image(thumb_url, images_dir, prefix=f"yt_{vid}")
            if not thumb_file:
                thumb_file = download_image(
                    f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", images_dir, prefix=f"yt_{vid}"
                )

            transcript_text = fetch_youtube_transcript(vid)
            results.append({
                "channel_name": ch["name"],
                "video_id": vid,
                "title": title,
                "url": watch_url,
                "published_iso": pub_str,
                "thumbnail_url": thumb_url,
                "thumbnail_file": thumb_file,
                "transcript": transcript_text,
                "transcript_chars": len(transcript_text),
            })

    return results


def fetch_youtube_transcript(video_id: str) -> str:
    """جلب التفريغ الصوتي العربي (أو الفرنسي/الإنجليزي كبديل) عبر youtube-transcript-api."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        api = YouTubeTranscriptApi()
        if hasattr(api, "fetch"):
            fetched = api.fetch(video_id, languages=["ar", "fr", "en"])
            lines = []
            for item in fetched:
                sec = int(getattr(item, "start", 0))
                mm, ss = divmod(sec, 60)
                txt = getattr(item, "text", "").strip()
                if txt:
                    lines.append(f"[{mm:02d}:{ss:02d}] {txt}")
            return "\n".join(lines)
        else:
            raw = YouTubeTranscriptApi.get_transcript(video_id, languages=["ar", "fr", "en"])
            lines = []
            for item in raw:
                sec = int(item.get("start", 0))
                mm, ss = divmod(sec, 60)
                txt = item.get("text", "").strip()
                if txt:
                    lines.append(f"[{mm:02d}:{ss:02d}] {txt}")
            return "\n".join(lines)
    except Exception as exc:
        return f"[تعذر جلب التفريغ الآلي للفيديو {video_id}: {exc}]"


def fetch_press_recent(hours: int = 24, images_dir: str = "workdir/images", filter_justice: bool = True) -> list:
    """استقطاب الأخبار الجديدة من خلاصات RSS الصحفية المغربية وتصفيتها زمنياً وموضوعياً."""
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    articles = []

    for feed in PRESS_RSS_FEEDS:
        try:
            xml_bytes = _http_get(feed["url"], timeout=15)
            root = ET.fromstring(xml_bytes)
        except Exception as exc:
            print(f"[WARN] Press RSS error for {feed['source']}: {exc}")
            continue

        for item in root.findall(".//item")[:40]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_raw = (item.findtext("pubDate") or "").strip()
            desc_html = (item.findtext("description") or "").strip()
            desc = BeautifulSoup(desc_html, "html.parser").get_text(" ", strip=True)

            pub_dt = None
            if pub_raw:
                try:
                    pub_dt = parsedate_to_datetime(pub_raw)
                    if pub_dt.tzinfo is None:
                        pub_dt = pub_dt.replace(tzinfo=datetime.timezone.utc)
                except Exception:
                    pub_dt = None
            if pub_dt and pub_dt < cutoff:
                continue

            combined = f"{title} {desc}"
            if filter_justice and not any(kw in combined for kw in JUSTICE_KEYWORDS):
                continue

            img_url = ""
            enclosure = item.find("enclosure")
            if enclosure is not None and enclosure.attrib.get("url"):
                img_url = enclosure.attrib["url"]
            if not img_url:
                m = re.search(r'<img[^>]+src="([^"]+)"', desc_html)
                if m:
                    img_url = m.group(1)

            img_file = download_image(img_url, images_dir, prefix="press") if img_url else ""
            articles.append({
                "source": feed["source"],
                "title": title,
                "url": link,
                "published": pub_raw,
                "summary": desc[:1500],
                "image_url": img_url,
                "image_file": img_file,
            })

    return articles


def fetch_custom_article(url: str, images_dir: str = "workdir/images") -> dict:
    """جلب مقال صحفي مخصص عبر رابطه المباشر (مفيد للنشرات الخاصة والطارئة)."""
    html_bytes = _http_get(url, timeout=20)
    soup = BeautifulSoup(html_bytes, "html.parser")
    og_title = soup.find("meta", property="og:title")
    title = (
        og_title["content"].strip()
        if og_title and og_title.get("content")
        else (soup.title.string.strip() if soup.title and soup.title.string else url)
    )
    og_img = soup.find("meta", property="og:image")
    img_url = og_img["content"].strip() if og_img and og_img.get("content") else ""
    img_file = download_image(img_url, images_dir, prefix="custom") if img_url else ""

    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 40]
    body = "\n".join(paragraphs[:18])[:6000]
    return {
        "source": url.split("/")[2] if "://" in url else "مصدر مخصص",
        "title": title,
        "url": url,
        "published": datetime.date.today().isoformat(),
        "summary": body,
        "image_url": img_url,
        "image_file": img_file,
    }
