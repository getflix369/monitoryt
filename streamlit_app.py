# -*- coding: utf-8 -*-
"""
واجهة Streamlit للراصد المؤسساتي الهجين — خلية الرصد والمواكبة الإعلامية
جاهزة للنشر المجاني مباشرة من GitHub على Streamlit Community Cloud.
"""
import os
import json
import datetime
import streamlit as st

from prompts import MONITORED_YOUTUBE_CHANNELS, PRESS_RSS_FEEDS
from scraper import fetch_youtube_recent, fetch_press_recent, fetch_custom_article
from ai_engine import run_hybrid_analysis
from generator import generate_reports

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKDIR = os.path.join(BASE_DIR, "workdir")
IMAGES_DIR = os.path.join(WORKDIR, "images")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data", "demo_payload.json")

os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

ARABIC_MONTHS = {
    1: "يناير", 2: "فبراير", 3: "مارس", 4: "أبريل",
    5: "ماي", 6: "يونيو", 7: "يوليوز", 8: "غشت",
    9: "شتنبر", 10: "أكتوبر", 11: "نونبر", 12: "دجنبر",
}


def default_date_badge() -> str:
    today = datetime.date.today()
    return f"بتاريخ {today.day} {ARABIC_MONTHS[today.month]} {today.year}"


def get_secret_gemini_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets:
            return str(st.secrets["GEMINI_API_KEY"])
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "")


st.set_page_config(
    page_title="الراصد المؤسساتي الهجين — المجلس الأعلى للسلطة القضائية",
    page_icon="⚖️",
    layout="wide",
)

# RTL Arabic Institutional Styling
st.markdown(
    """
    <style>
    html, body, [class*="css"], .stApp {
        direction: rtl;
        text-align: right;
        font-family: "Noto Naskh Arabic", "Noto Kufi Arabic", Tahoma, Arial, sans-serif;
    }
    .main-banner {
        background: linear-gradient(135deg, #163A4A 0%, #1B6B82 100%);
        color: #FFFFFF;
        padding: 1.2rem 1.5rem;
        border-radius: 10px;
        border-right: 6px solid #A8823C;
        margin-bottom: 1.2rem;
    }
    .main-banner h1 {
        margin: 0;
        font-size: 1.55rem;
        color: #FFFFFF;
    }
    .main-banner p {
        margin: 0.35rem 0 0 0;
        color: #E2EEF4;
        font-size: 0.95rem;
    }
    div.stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Session state initialization
for key, val in {
    "articles": [],
    "videos": [],
    "doc1_json": "[]",
    "doc2_json": "[]",
    "manual_p1": "",
    "manual_p2": "",
    "generated_files": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

st.markdown(
    """
    <div class="main-banner">
      <h1>⚖️ الراصد المؤسساتي الهجين — خلية الرصد والمواكبة الإعلامية</h1>
      <p>إعداد وإصدار «النشرة الدورية للرصد والمواكبة الإعلامية» و«المواكبة الإعلامية لقنوات يوتيوب» بصيغتي PDF وWord</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ إعدادات التشغيل الهجين")
    mode = st.radio(
        "وضع التحليل الذكي:",
        options=["gemini", "manual", "ollama"],
        format_func=lambda m: {
            "gemini": "☁️ Gemini API (سحابي سريع)",
            "manual": "📋 الوضع اليدوي (مجاني 100% بدون API)",
            "ollama": "💻 Ollama (محلي 100% — لا يعمل على السحابة)",
        }[m],
    )

    date_badge = st.text_input("تاريخ النشرة (على الغلاف):", value=default_date_badge())
    date_slug = st.text_input("رمز الملف (Date Slug):", value=datetime.date.today().isoformat())

    api_key = ""
    gemini_model = "gemini-3.8-flash"
    ollama_url = "http://localhost:11434"
    ollama_model = "qwen2.5:14b"

    if mode == "gemini":
        default_k = get_secret_gemini_key()
        api_key = st.text_input(
            "مفتاح Gemini API:",
            value=default_k,
            type="password",
            help="يمكنك حفظه في Streamlit Secrets باسم GEMINI_API_KEY.",
        )
        gemini_choice = st.selectbox(
            "نموذج Gemini:",
            ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "إدخال اسم نموذج يدوياً..."],
        )
        if gemini_choice == "إدخال اسم نموذج يدوياً...":
            gemini_model = st.text_input("اسم النموذج:", value="gemini-3.8-flash")
        else:
            gemini_model = gemini_choice
    elif mode == "ollama":
        ollama_url = st.text_input("رابط خادم Ollama:", value="http://localhost:11434")
        ollama_model = st.text_input("اسم النموذج المحلي:", value="qwen2.5:14b")

    st.divider()
    st.caption(f"📺 القنوات المرصودة: {len(MONITORED_YOUTUBE_CHANNELS)} قنوات")
    st.caption(f"📰 المنابر الصحفية (RSS): {len(PRESS_RSS_FEEDS)} منابر")

# Step 1: Data Acquisition
st.subheader("1️⃣ استقطاب المواد الإعلامية (أو تحميل نموذج تجريبي)")
col1, col2, col3 = st.columns([1, 1, 2])
with col1:
    hours = st.number_input("نطاق الرصد (ساعات):", min_value=6, max_value=168, value=24, step=6)
with col2:
    filter_justice = st.checkbox("تصفية الصحافة بكلمات العدالة والقضاء", value=True)
with col3:
    custom_urls_raw = st.text_area(
        "روابط مقالات إضافية (رابط في كل سطر — اختياري):",
        height=68,
        placeholder="https://example.com/article-1",
    )

b1, b2 = st.columns(2)
with b1:
    if st.button("🔍 جلب الأخبار وحلقات يوتيوب الآن", type="primary"):
        with st.spinner("جاري استقطاب الصحافة المغربية وخلاصات القنوات السبع..."):
            articles = fetch_press_recent(
                hours=int(hours), images_dir=IMAGES_DIR, filter_justice=filter_justice
            )
            for line in custom_urls_raw.splitlines():
                u = line.strip()
                if u:
                    try:
                        articles.insert(0, fetch_custom_article(u, images_dir=IMAGES_DIR))
                    except Exception as exc:
                        st.warning(f"تعذر جلب الرابط {u}: {exc}")
            videos = fetch_youtube_recent(hours=int(hours), images_dir=IMAGES_DIR)
            st.session_state["articles"] = articles
            st.session_state["videos"] = videos
        st.success(f"تم جلب {len(articles)} مقالاً صحفياً و {len(videos)} حلقة يوتيوب نشطة.")

with b2:
    if st.button("🧪 تحميل بيانات تجريبية جاهزة (للاختبار الفوري)"):
        if os.path.exists(SAMPLE_PATH):
            with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
                demo = json.load(f)
            st.session_state["doc1_json"] = json.dumps(demo.get("doc1_sections", []), ensure_ascii=False, indent=2)
            st.session_state["doc2_json"] = json.dumps(demo.get("doc2_videos", []), ensure_ascii=False, indent=2)
            st.success("تم تحميل البيانات التجريبية في حقول المراجعة بالأسفل. يمكنك التوليد مباشرة!")
        else:
            st.error("ملف البيانات التجريبية غير موجود.")

if st.session_state["articles"] or st.session_state["videos"]:
    with st.expander(
        f"عرض المواد المستقطبة ({len(st.session_state['articles'])} مقال | {len(st.session_state['videos'])} فيديو)"
    ):
        st.write("**المقالات الصحفية:**", [f"{a['source']}: {a['title']}" for a in st.session_state["articles"]])
        st.write("**حلقات يوتيوب النشطة:**", [f"{v['channel_name']}: {v['title']}" for v in st.session_state["videos"]])

# Step 2: Hybrid AI Analysis
st.subheader("2️⃣ التحليل التحريري وفق البرومبتات الماستر")
if st.button("🤖 تشغيل التحليل / تجهيز البرومبتات", type="primary"):
    if not st.session_state["articles"] and not st.session_state["videos"]:
        st.warning("يرجى جلب المواد الإعلامية أولاً في الخطوة 1 (أو تحميل البيانات التجريبية).")
    else:
        with st.spinner("جاري تنفيذ التحليل الهجين..."):
            try:
                res = run_hybrid_analysis(
                    mode=mode,
                    date_badge=date_badge,
                    articles=st.session_state["articles"],
                    videos=st.session_state["videos"],
                    api_key=api_key,
                    gemini_model=gemini_model,
                    ollama_url=ollama_url,
                    ollama_model=ollama_model,
                )
                if mode == "manual":
                    st.session_state["manual_p1"] = res.get("doc1_prompt_ready", "")
                    st.session_state["manual_p2"] = res.get("doc2_prompt_ready", "")
                    st.info("تم تجهيز البرومبتين المعبّأين بالأسفل. انسخهما إلى أي ذكاء اصطناعي ثم الصق ناتج JSON في الخطوة 3.")
                else:
                    st.session_state["doc1_json"] = json.dumps(res.get("doc1_sections", []), ensure_ascii=False, indent=2)
                    st.session_state["doc2_json"] = json.dumps(res.get("doc2_videos", []), ensure_ascii=False, indent=2)
                    st.success("اكتمل التحليل بنجاح! راجع مخرجات JSON في الخطوة 3 ثم ولّد الوثائق.")
            except Exception as exc:
                st.error(f"حدث خطأ أثناء التحليل: {exc}")

if st.session_state["manual_p1"] or st.session_state["manual_p2"]:
    with st.expander("📋 البرومبتات الجاهزة للنسخ (الوضع اليدوي)", expanded=True):
        st.text_area("برومبت الوثيقة الأولى (النشرة الدورية للرصد الشامل):", value=st.session_state["manual_p1"], height=200)
        st.text_area("برومبت الوثيقة الثانية (المواكبة الإعلامية لقنوات يوتيوب):", value=st.session_state["manual_p2"], height=200)

# Step 3: Review JSON & Generate PDF / DOCX
st.subheader("3️⃣ مراجعة المخرجات وتصدير PDF وWord (DOCX)")
c_j1, c_j2 = st.columns(2)
with c_j1:
    doc1_text = st.text_area("بيانات الوثيقة الأولى (doc1_sections JSON):", value=st.session_state["doc1_json"], height=260)
with c_j2:
    doc2_text = st.text_area("بيانات الوثيقة الثانية (doc2_videos JSON):", value=st.session_state["doc2_json"], height=260)

st.session_state["doc1_json"] = doc1_text
st.session_state["doc2_json"] = doc2_text

if st.button("📄 توليد ملفات PDF وWord الرسمية", type="primary"):
    try:
        d1 = json.loads(doc1_text) if doc1_text.strip() else []
        d2 = json.loads(doc2_text) if doc2_text.strip() else []
        if not d1 and not d2:
            st.warning("البيانات فارغة. حمّل البيانات التجريبية أو نفّذ التحليل أولاً.")
        else:
            with st.spinner("جاري بناء الوثائق بالتصميم المؤسساتي الرسمي..."):
                files = generate_reports(
                    date_badge=date_badge,
                    date_slug=date_slug,
                    doc1_sections=d1,
                    doc2_videos=d2,
                    images_dir=IMAGES_DIR,
                    output_dir=OUTPUTS_DIR,
                )
                st.session_state["generated_files"] = files
            st.success("تم توليد جميع الملفات بنجاح!")
    except json.JSONDecodeError as exc:
        st.error(f"صيغة JSON غير صالحة: {exc}")
    except Exception as exc:
        st.error(f"فشل توليد الوثائق: {exc}")

if st.session_state["generated_files"]:
    st.markdown("### 📥 تحميل الوثائق المولّدة")
    labels = {
        "doc1_pdf": "📕 النشرة الدورية للرصد الشامل (PDF)",
        "doc1_docx": "📘 النشرة الدورية للرصد الشامل (Word DOCX)",
        "doc2_pdf": "📕 المواكبة الإعلامية لقنوات يوتيوب (PDF)",
        "doc2_docx": "📘 المواكبة الإعلامية لقنوات يوتيوب (Word DOCX)",
    }
    cols = st.columns(2)
    for idx, (k, fname) in enumerate(st.session_state["generated_files"].items()):
        fpath = os.path.join(OUTPUTS_DIR, fname)
        if os.path.exists(fpath):
            with open(fpath, "rb") as f:
                cols[idx % 2].download_button(
                    label=labels.get(k, fname),
                    data=f.read(),
                    file_name=fname,
                    mime="application/pdf" if fname.endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key=f"dl_{k}",
                )
