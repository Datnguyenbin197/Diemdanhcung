from datetime import date

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from ai.face_engine import FaceEngine
from db.database import DatabaseManager
from ui.theme import (
    apply_custom_theme,
    render_hero,
    render_role_badge,
    render_sidebar_brand,
    render_stat_card,
)

st.set_page_config(
    page_title="Điểm Danh Bằng Hình Ảnh",
    page_icon="📸",
    layout="wide",
)

apply_custom_theme()
render_sidebar_brand()

render_hero(
    title="📸 Điểm Danh Bằng Hình Ảnh",
    subtitle="Tải lên hoặc chụp ảnh buổi cúng để InsightFace quét toàn bộ khuôn mặt và ghi nhận tham gia.",
    badge="Quét đa khuôn mặt",
)


@st.cache_resource
def get_face_engine() -> FaceEngine:
    return FaceEngine("buffalo_l")


db = DatabaseManager()

col_left, col_right = st.columns([1, 1.4])

with col_left:
    with st.container(border=True):
        st.subheader("⚙️ Thiết lập buổi cúng")
        ngay_cung = st.date_input("📅 Ngày cúng cầu nguyện:", value=date.today())
        similarity_threshold = st.slider(
            "🎯 Ngưỡng nhận diện InsightFace (cao hơn = khắt khe hơn):",
            min_value=0.25,
            max_value=0.65,
            value=0.40,
            step=0.01,
            help="Gợi ý: 0.35 – 0.42 cho ảnh chụp xa đông người; 0.45 – 0.55 cho ảnh chụp gần.",
        )

with col_right:
    with st.container(border=True):
        st.subheader("🖼️ Chọn hình ảnh buổi cúng")
        nguon_anh = st.radio(
            "Nguồn hình ảnh:",
            ["Tải ảnh từ máy", "Chụp trực tiếp từ Camera"],
            horizontal=True,
        )

        uploaded_images = []
        if nguon_anh == "Tải ảnh từ máy":
            files = st.file_uploader(
                "Chọn 1 hoặc nhiều ảnh buổi cúng:",
                type=["jpg", "jpeg", "png"],
                accept_multiple_files=True,
            )
            if files:
                uploaded_images = files
        else:
            cam_img = st.camera_input("Chụp ảnh buổi cúng")
            if cam_img:
                uploaded_images = [cam_img]

        scan_clicked = st.button(
            "🔍 Quét hình ảnh điểm danh",
            type="primary",
            use_container_width=True,
            disabled=not bool(uploaded_images),
        )

if uploaded_images and scan_clicked:
    known_entries = db.get_all_encodings()
    if not known_entries:
        st.warning("⚠️ Chưa có dữ liệu khuôn mặt nào! Vui lòng vào trang **Thêm hình ảnh** trước.")
    else:
        try:
            engine = get_face_engine()
        except Exception as err:
            st.error(f"❌ Lỗi khởi tạo InsightFace: {err}")
            st.stop()

        migrated = db.sync_encodings_with_engine(engine)
        if migrated:
            known_entries = db.get_all_encodings()

        all_recognized = {}
        annotated_results = []

        with st.spinner("🤖 InsightFace đang quét và nhận diện các khuôn mặt..."):
            for idx, img_file in enumerate(uploaded_images, start=1):
                pil_img = Image.open(img_file).convert("RGB")
                img_rgb = np.array(pil_img)
                res = engine.scan_image(
                    img_rgb,
                    known_entries,
                    similarity_threshold=similarity_threshold,
                )
                annotated_results.append((f"Ảnh {idx}", res))
                for person in res["recognized"]:
                    all_recognized[person["id"]] = person

        st.session_state["scan_results"] = {
            "ngay": ngay_cung.strftime("%Y-%m-%d"),
            "annotated": annotated_results,
            "recognized": sorted(
                all_recognized.values(),
                key=lambda x: (x["thanh_phan"], x["ten"]),
            ),
        }

scan_data = st.session_state.get("scan_results")
if scan_data:
    st.markdown("<div style='height: 0.8rem'></div>", unsafe_allow_html=True)
    total_faces = sum(r["total_faces"] for _, r in scan_data["annotated"])
    total_unknown = sum(r["unknown_count"] for _, r in scan_data["annotated"])
    recognized_list = scan_data["recognized"]

    k1, k2, k3 = st.columns(3)
    with k1:
        render_stat_card("🙂", "Tổng khuôn mặt phát hiện", str(total_faces), accent="#38BDF8")
    with k2:
        render_stat_card("✅", "Nhận diện được", str(len(recognized_list)), accent="#10B981")
    with k3:
        render_stat_card("❓", "Chưa nhận diện", str(total_unknown), accent="#EF4444")

    st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
    st.subheader("🖼️ Ảnh kết quả sau khi quét")
    img_cols = st.columns(min(len(scan_data["annotated"]), 2))
    for i, (title, res) in enumerate(scan_data["annotated"]):
        with img_cols[i % len(img_cols)]:
            with st.container(border=True):
                st.image(
                    res["annotated_image"],
                    caption=(
                        f"{title} · Phát hiện: {res['total_faces']} | "
                        f"Nhận diện: {len(res['recognized'])} | Chưa rõ: {res['unknown_count']}"
                    ),
                    use_container_width=True,
                )

    st.markdown("<div style='height: 0.8rem'></div>", unsafe_allow_html=True)
    st.subheader("👥 Danh sách người có mặt trong ảnh")
    if not recognized_list:
        st.info("Không nhận diện được thành viên nào khớp với dữ liệu đã lưu.")
    else:
        with st.container(border=True):
            badges_html = " ".join(
                f"<span style='display:inline-flex;align-items:center;gap:6px;margin:4px 6px 4px 0;"
                f"padding:6px 12px;border-radius:10px;background:rgba(15,23,42,0.7);"
                f"border:1px solid rgba(148,163,184,0.22);'>"
                f"<b style='color:#F8FAFC'>{p['ten']}</b> {render_role_badge(p['thanh_phan'])}"
                f"</span>"
                for p in recognized_list
            )
            st.markdown(badges_html, unsafe_allow_html=True)

            st.markdown("<div style='height: 0.6rem'></div>", unsafe_allow_html=True)
            df_res = pd.DataFrame(
                [
                    {
                        "STT": idx,
                        "Tên": p["ten"],
                        "Thành phần": p["thanh_phan"],
                    }
                    for idx, p in enumerate(recognized_list, start=1)
                ]
            )
            st.dataframe(df_res, use_container_width=True, hide_index=True)

            if st.button(
                f"💾 Lưu điểm danh cho ngày {scan_data['ngay']}",
                type="primary",
                use_container_width=True,
            ):
                ids = [p["id"] for p in recognized_list]
                added = db.mark_attendance(ids, scan_data["ngay"], ghi_chu="AI quét ảnh")
                st.success(
                    f"✅ Đã lưu điểm danh cho {len(ids)} người vào ngày {scan_data['ngay']} "
                    f"(thêm mới {added} lượt)."
                )
