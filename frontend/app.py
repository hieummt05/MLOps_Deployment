import os
import time

import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")
APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")

# ============================================================
#  Page config
# ============================================================
st.set_page_config(
    page_title="Spotify Reviews Sentiment",
    page_icon="🎵",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ============================================================
#  Custom CSS — Spotify branding
# ============================================================
st.markdown(
    """
<style>
    /* Hide Streamlit chrome */
    #MainMenu, footer, header {visibility: hidden;}

    /* Background gradient */
    .stApp {
        background: linear-gradient(180deg, #191414 0%, #000000 100%);
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: #000000;
        border-right: 1px solid #1f1f1f;
    }
    [data-testid="stSidebar"] * { color: #b3b3b3 !important; }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] strong {
        color: #ffffff !important;
    }

    /* Hero title */
    .hero-title {
        font-size: 3.5rem;
        font-weight: 900;
        background: linear-gradient(45deg, #1DB954 0%, #1ED760 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.1;
        letter-spacing: -0.02em;
    }
    .hero-subtitle {
        color: #b3b3b3;
        font-size: 1.05rem;
        margin: 0.4rem 0 2rem 0;
    }

    /* Result card */
    .result-card {
        background: linear-gradient(135deg, rgba(29,185,84,0.18) 0%, rgba(0,0,0,0.4) 100%);
        border-radius: 18px;
        padding: 2rem 2rem;
        margin: 1.5rem 0;
        border: 1px solid rgba(29,185,84,0.35);
        backdrop-filter: blur(10px);
    }
    .result-card.negative {
        background: linear-gradient(135deg, rgba(255,75,75,0.18) 0%, rgba(0,0,0,0.4) 100%);
        border-color: rgba(255,75,75,0.35);
    }
    .result-card.neutral {
        background: linear-gradient(135deg, rgba(255,165,0,0.15) 0%, rgba(0,0,0,0.4) 100%);
        border-color: rgba(255,165,0,0.3);
    }

    .result-label {
        font-size: 2.6rem;
        font-weight: 900;
        margin: 0;
        line-height: 1;
        letter-spacing: -0.02em;
    }
    .result-label.positive { color: #1DB954; }
    .result-label.negative { color: #FF4B4B; }
    .result-label.neutral  { color: #FFA500; }

    .result-confidence {
        color: #b3b3b3;
        font-size: 1rem;
        margin-top: 0.5rem;
    }
    .result-confidence b { color: #ffffff; }

    /* Primary button — Spotify pill */
    .stButton button[kind="primary"] {
        background-color: #1DB954 !important;
        color: white !important;
        border-radius: 500px !important;
        font-weight: 700 !important;
        padding: 0.7rem 2.5rem !important;
        border: none !important;
        transition: all 0.15s ease-in-out !important;
        text-transform: none !important;
    }
    .stButton button[kind="primary"]:hover {
        background-color: #1ED760 !important;
        transform: scale(1.04);
    }

    /* Sample chip buttons (secondary) */
    .stButton button[kind="secondary"] {
        background-color: rgba(255,255,255,0.07) !important;
        color: #b3b3b3 !important;
        border-radius: 999px !important;
        border: 1px solid rgba(255,255,255,0.1) !important;
        font-size: 0.85rem !important;
        font-weight: 500 !important;
        padding: 0.35rem 1rem !important;
    }
    .stButton button[kind="secondary"]:hover {
        background-color: rgba(255,255,255,0.13) !important;
        color: white !important;
    }

    /* Textarea */
    .stTextArea textarea {
        background-color: #1f1f1f !important;
        color: white !important;
        border: 1px solid #2a2a2a !important;
        border-radius: 8px !important;
        font-size: 1rem !important;
    }
    .stTextArea textarea:focus {
        border-color: #1DB954 !important;
        box-shadow: 0 0 0 1px #1DB954 !important;
    }

    /* Progress bar */
    [data-testid="stProgressBar"] > div > div > div > div {
        background: linear-gradient(90deg, #1DB954, #1ED760) !important;
    }

    /* Metric cards */
    [data-testid="stMetric"] {
        background-color: rgba(255,255,255,0.04);
        border-radius: 10px;
        padding: 1rem;
        border: 1px solid rgba(255,255,255,0.06);
    }

    /* Body text */
    .stMarkdown p, .stMarkdown li { color: #d2d2d2; }

    /* Footer */
    .footer-note {
        color: #666;
        font-size: 0.82rem;
        text-align: center;
        margin-top: 3rem;
        padding-top: 1.5rem;
        border-top: 1px solid #1f1f1f;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ============================================================
#  Sidebar
# ============================================================
with st.sidebar:
    st.markdown("# 🎵 Spotify Reviews")
    st.markdown("**Sentiment Analysis MLOps**")
    st.markdown("---")

    st.markdown("### 📋 Giới thiệu")
    st.markdown(
        "Phân tích cảm xúc bình luận tiếng Việt từ Spotify trên "
        "Google Play. Stack đầy đủ vòng đời MLOps: data → train → "
        "registry → serve → monitor."
    )

    st.markdown("### ⚙️ Tech stack")
    st.markdown(
        """
- **Frontend:** Streamlit
- **Backend:** FastAPI
- **Model:** TF-IDF + LR (sklearn)
- **Tracking:** MLflow + MinIO + MySQL
- **Registry:** Harbor
- **GitOps:** ArgoCD + GitHub Actions
- **Cluster:** Kubernetes / k3d
"""
    )

    st.markdown("### 🩺 Trạng thái")
    if st.button("Kiểm tra API", use_container_width=True):
        with st.spinner("Đang ping..."):
            try:
                r = requests.get(f"{BACKEND_URL}/api/health", timeout=3)
                if r.ok:
                    st.success("✅ Backend healthy")
                else:
                    st.warning(f"Backend: HTTP {r.status_code}")
            except Exception as exc:
                st.error(f"❌ {exc}")

    st.markdown("---")
    st.caption(f"Backend: `{BACKEND_URL}`")
    st.caption(f"Version: `{APP_VERSION}`")
    st.caption("👨‍💻 Trinh & Hiếu · 2026")

# ============================================================
#  Hero
# ============================================================
st.markdown('<h1 class="hero-title">Spotify Reviews</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-subtitle">Phân tích cảm xúc bình luận tiếng Việt · Real MLOps không phải demo 🎯</p>',
    unsafe_allow_html=True,
)

# ============================================================
#  Sample chips
# ============================================================
SAMPLES = [
    "App nghe nhạc rất hay, giao diện đẹp, recommend cho mọi người",
    "App tệ quá, hay crash, không nghe được offline",
    "Chất lượng âm thanh tốt nhưng giá premium hơi cao",
    "Bị mất account sau khi update, mất hết playlist",
    "Trải nghiệm tuyệt vời, podcast phong phú đa dạng",
]

if "input_text" not in st.session_state:
    st.session_state.input_text = ""

st.markdown("##### 🎲 Hoặc thử với mẫu sẵn:")
chip_cols = st.columns(len(SAMPLES))
for i, sample in enumerate(SAMPLES):
    label_short = f"Mẫu {i+1}"
    if chip_cols[i].button(label_short, key=f"chip_{i}", help=sample, use_container_width=True):
        st.session_state.input_text = sample

# ============================================================
#  Input + Action
# ============================================================
text = st.text_area(
    "Nhập review:",
    value=st.session_state.input_text,
    height=140,
    placeholder="vd: app này nghe nhạc rất hay, không có quảng cáo...",
    label_visibility="collapsed",
)

btn_col1, btn_col2, _ = st.columns([2, 1, 5])
with btn_col1:
    analyze_btn = st.button("🎯 Phân tích", type="primary", use_container_width=True)
with btn_col2:
    if st.button("🧹 Xoá", use_container_width=True):
        st.session_state.input_text = ""
        st.rerun()

# ============================================================
#  Predict
# ============================================================
LABEL_TEXT = {"positive": "Tích cực", "negative": "Tiêu cực", "neutral": "Trung lập"}
LABEL_EMOJI = {"positive": "😊", "negative": "😞", "neutral": "😐"}
LABEL_CSS = {"positive": "positive", "negative": "negative", "neutral": "neutral"}

if analyze_btn and text.strip():
    with st.spinner("Đang phân tích cảm xúc..."):
        rtt_start = time.time()
        try:
            r = requests.post(
                f"{BACKEND_URL}/api/predict", json={"text": text}, timeout=10
            )
            r.raise_for_status()
            data = r.json()
            rtt_ms = int((time.time() - rtt_start) * 1000)
        except Exception as exc:
            st.error(f"❌ Lỗi gọi backend: {exc}")
            st.stop()

    label = data.get("label", "?")
    score = data.get("score", 0.0)
    probs = data.get("probabilities", {})

    css_class = LABEL_CSS.get(label, "neutral")
    emoji = LABEL_EMOJI.get(label, "🤔")
    label_vn = LABEL_TEXT.get(label, label)

    st.markdown(
        f"""
<div class="result-card {css_class}">
  <div style="display: flex; align-items: center; gap: 1.5rem;">
    <div style="font-size: 4rem;">{emoji}</div>
    <div>
      <div class="result-label {css_class}">{label_vn}</div>
      <div class="result-confidence">Độ tin cậy: <b>{score:.1%}</b></div>
    </div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    if probs:
        st.markdown("##### 📊 Phân phối xác suất")
        for k, v in sorted(probs.items(), key=lambda x: -x[1]):
            label_vn_k = LABEL_TEXT.get(k, k)
            cols = st.columns([2, 8, 2])
            cols[0].markdown(f"**{label_vn_k}**")
            cols[1].progress(min(max(float(v), 0.0), 1.0))
            cols[2].markdown(f"`{v:.1%}`")

    m1, m2, m3 = st.columns(3)
    m1.metric("⚡ Server latency", f"{data.get('latency_ms', 0)} ms")
    m2.metric("🌐 RTT", f"{rtt_ms} ms")
    m3.metric("🎯 Score", f"{score:.4f}")

    with st.expander("🔬 Raw response JSON"):
        st.json(data)
elif analyze_btn:
    st.warning("⚠️ Hãy nhập review trước khi bấm Phân tích!")

# ============================================================
#  Footer
# ============================================================
st.markdown(
    '<div class="footer-note">'
    "🔬 Đồ án chuyên ngành — MLOps cho microservices trên Kubernetes · "
    "<a href='https://github.com/Hiunehihi/MLOps_Deployment' "
    "style='color:#1DB954;'>GitHub</a>"
    "</div>",
    unsafe_allow_html=True,
)
