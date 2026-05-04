import os
import requests
import streamlit as st

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="Spotify Reviews Sentiment", page_icon=":musical_note:")
st.title("Spotify Reviews Sentiment 🎵 (CI/CD demo)")
st.caption(f"Backend: {BACKEND_URL}")

text = st.text_area("Nhập review tiếng Việt", height=160)

if st.button("Phân tích", type="primary") and text.strip():
    try:
        r = requests.post(f"{BACKEND_URL}/api/predict", json={"text": text}, timeout=10)
        r.raise_for_status()
        data = r.json()
    except Exception as exc:
        st.error(f"Lỗi gọi backend: {exc}")
    else:
        label = data.get("label", "?")
        score = data.get("score", 0.0)
        if label == "positive":
            st.success(f"Tích cực ({score:.2%})")
        elif label == "negative":
            st.error(f"Tiêu cực ({score:.2%})")
        else:
            st.info(f"{label} ({score:.2%})")
        st.json(data)

st.divider()
st.caption("Health: /api/health, Model: /model/predict, Drift: /evidently")
# trigger CI re-run
