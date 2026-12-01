import os

import pandas as pd
import streamlit as st

from ai.face_engine import FaceEngine, save_member_photos
from db.database import DatabaseManager, THANH_PHAN_LIST
from ui.theme import render_hero

render_hero(
    title="🖼️ Thêm Hình Ảnh Dữ Liệu Khuôn Mặt",
    subtitle="Đăng ký thành viên mới hoặc bổ sung thêm ảnh mẫu (lưu tự động theo quy ước Ten_SoThuTuAnh.jpg).",
    badge="Huấn luyện dữ liệu AI",
)

DATA_DIR = "Data_khuonmat"
os.makedirs(DATA_DIR, exist_ok=True)


@st.cache_resource
def get_face_engine() -> FaceEngine:
    return FaceEngine("buffalo_l")


db = DatabaseManager()

col_form, col_list = st.columns([1.05, 1.15])

with col_form:
    with st.container(border=True):
        st.subheader("📝 Nhập thông tin & Thêm ảnh")
        nguon_anh = st.radio(
            "Cách thêm ảnh:",
            ["Tải file ảnh lên (có thể chọn nhiều ảnh)", "Chụp trực tiếp từ Camera"],
            horizontal=True,
        )
        with st.form("form_them_anh", clear_on_submit=True):
            ten = st.text_input("Họ và Tên (VD: Nguyễn Văn A)")
            thanh_phan = st.radio("Thành phần:", THANH_PHAN_LIST, horizontal=True)

            images_input = []
            if nguon_anh == "Tải file ảnh lên (có thể chọn nhiều ảnh)":
                files = st.file_uploader(
                    "Chọn ảnh rõ mặt:",
                    type=["jpg", "jpeg", "png"],
                    accept_multiple_files=True,
                )
                if files:
                    images_input = files
            else:
                cam_photo = st.camera_input("Chụp ảnh khuôn mặt")
                if cam_photo:
                    images_input = [cam_photo]

            submitted = st.form_submit_button(
                "💾 Lưu Ảnh & Cập Nhật AI",
                type="primary",
                use_container_width=True,
            )

            if submitted:
                if not ten.strip() or not images_input:
                    st.error("⚠️ Vui lòng nhập Tên và chọn ít nhất 1 hình ảnh!")
                else:
                    try:
                        engine = get_face_engine()
                    except Exception as err:
                        st.error(f"❌ Lỗi khởi tạo InsightFace: {err}")
                        st.stop()

                    tv_id = db.add_or_get_member(ten, thanh_phan)
                    with st.spinner("🤖 AI đang trích xuất đặc trưng khuôn mặt..."):
                        saved_files, errors = save_member_photos(
                            db, engine, tv_id, ten, images_input, DATA_DIR
                        )

                    if saved_files:
                        st.success(
                            f"✅ Đã lưu {len(saved_files)} ảnh cho **{ten}** ({thanh_phan}): "
                            + ", ".join(saved_files)
                        )
                    for e in errors:
                        st.warning(f"⚠️ {e}")

with col_list:
    with st.container(border=True):
        st.subheader("📋 Danh sách thành viên đã có dữ liệu")
        filter_tp = st.radio("Lọc theo thành phần:", ["Tất cả"] + THANH_PHAN_LIST, horizontal=True)
        members = db.list_members(
            thanh_phan=None if filter_tp == "Tất cả" else filter_tp
        )
        if not members:
            st.info("Chưa có thành viên nào được lưu.")
        else:
            df_members = pd.DataFrame(
                [
                    {
                        "ID": m["id"],
                        "Tên": m["ten"],
                        "Thành phần": m["thanh_phan"],
                        "Số ảnh mẫu": m["so_anh"],
                    }
                    for m in members
                ]
            )
            st.dataframe(df_members, use_container_width=True, hide_index=True, height=340)

            with st.expander("🗑️ Xóa nhanh thành viên"):
                options = {f"{m['ten']} ({m['thanh_phan']}) - ID {m['id']}": m["id"] for m in members}
                chon_xoa = st.selectbox("Chọn thành viên cần xóa:", list(options.keys()))
                if st.button("Xác nhận xóa", type="secondary"):
                    db.delete_member(options[chon_xoa])
                    st.success("✅ Đã xóa thành viên và ảnh mẫu.")
                    st.rerun()
