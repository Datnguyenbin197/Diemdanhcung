from datetime import date

import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from ai.face_engine import FaceEngine
from db.database import DatabaseManager
from ui.theme import render_hero, render_role_badge, render_stat_card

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
        deep_scan = st.checkbox(
            "🔭 Quét kỹ ảnh chụp xa / đông người",
            value=True,
            help="Chia ảnh thành các vùng chồng lấn để bắt rõ khuôn mặt nhỏ ở hàng sau.",
        )
        compact_labels = st.checkbox(
            "🏷️ Đánh số gọn (#1, #2...) trên ảnh",
            value=False,
            help="Tránh nhãn tên dài đè lên khuôn mặt người đứng phía dưới trong ảnh đông.",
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
                    deep_scan=deep_scan,
                    compact_labels=compact_labels,
                )
                annotated_results.append((f"Ảnh {idx}", res))
                for person in res["recognized"]:
                    prev = all_recognized.get(person["id"])
                    if prev is None or person["similarity"] > prev["similarity"]:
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
    st.subheader("👥 Xác nhận danh sách điểm danh")
    with st.container(border=True):
        recognized_ids = {p["id"] for p in recognized_list}

        if recognized_list:
            badges_parts = []
            for p in recognized_list:
                tag_html = f"<code style='color:#FCD34D'>{p['tag']}</code> " if p.get("tag") else ""
                badges_parts.append(
                    f"<span style='display:inline-flex;align-items:center;gap:6px;margin:4px 6px 4px 0;"
                    f"padding:6px 12px;border-radius:10px;background:rgba(15,23,42,0.7);"
                    f"border:1px solid rgba(148,163,184,0.22);'>"
                    f"{tag_html}<b style='color:#F8FAFC'>{p['ten']}</b> {render_role_badge(p['thanh_phan'])}"
                    f"<span style='font-size:0.78rem;color:#94A3B8'>{p.get('similarity_pct', 0)}%</span>"
                    f"</span>"
                )
            st.markdown(" ".join(badges_parts), unsafe_allow_html=True)
            st.markdown("<div style='height: 0.6rem'></div>", unsafe_allow_html=True)

            df_confirm = pd.DataFrame(
                [
                    {
                        "ID": p["id"],
                        "Chọn": True,
                        "Nhãn": p.get("tag") or f"#{idx}",
                        "Tên": p["ten"],
                        "Thành phần": p["thanh_phan"],
                        "Độ giống (%)": p.get("similarity_pct", 0.0),
                    }
                    for idx, p in enumerate(recognized_list, start=1)
                ]
            )
            edited_confirm = st.data_editor(
                df_confirm,
                column_config={
                    "ID": None,
                    "Chọn": st.column_config.CheckboxColumn("Có mặt", default=True),
                    "Nhãn": st.column_config.TextColumn("Nhãn", disabled=True),
                    "Tên": st.column_config.TextColumn("Tên", disabled=True),
                    "Thành phần": st.column_config.TextColumn("Thành phần", disabled=True),
                    "Độ giống (%)": st.column_config.NumberColumn("Độ giống (%)", format="%.1f%%", disabled=True),
                },
                hide_index=True,
                use_container_width=True,
                key="confirm_attendance_editor",
            )
            checked_ids = [
                int(row["ID"])
                for _, row in edited_confirm.iterrows()
                if bool(row["Chọn"])
            ]
        else:
            st.info("AI chưa nhận diện được thành viên nào trong ảnh. Bạn có thể chọn bổ sung thủ công bên dưới.")
            checked_ids = []

        # Thêm bổ sung người bị AI bỏ sót
        all_members = db.list_members()
        missing_members = [m for m in all_members if m["id"] not in recognized_ids]
        extra_options = {f"{m['ten']} ({m['thanh_phan']})": m["id"] for m in missing_members}
        extra_selected = st.multiselect(
            "➕ Thêm bổ sung thành viên bị AI bỏ sót (nếu có):",
            options=list(extra_options.keys()),
        )
        extra_ids = [extra_options[label] for label in extra_selected]

        final_ids = sorted(set(checked_ids + extra_ids))
        if st.button(
            f"💾 Lưu điểm danh cho {len(final_ids)} người (ngày {scan_data['ngay']})",
            type="primary",
            use_container_width=True,
            disabled=not bool(final_ids),
        ):
            added = db.mark_attendance(final_ids, scan_data["ngay"], ghi_chu="AI quét ảnh")
            st.success(
                f"✅ Đã lưu điểm danh cho {len(final_ids)} người vào ngày {scan_data['ngay']} "
                f"(thêm mới {added} lượt)."
            )
