import os

import streamlit as st

from ai.face_engine import FaceEngine, save_member_photos
from db.database import DatabaseManager, THANH_PHAN_LIST
from ui.theme import render_hero, render_role_badge

render_hero(
    title="📋 Danh Sách Thành Viên & Ảnh Nhận Diện",
    subtitle="Tra cứu, chỉnh sửa thông tin (Tên, Thành phần), bổ sung hoặc xóa ảnh nhận diện của từng thành viên.",
    badge="Quản lý hồ sơ",
)

DATA_DIR = "Data_khuonmat"


@st.cache_resource
def get_face_engine() -> FaceEngine:
    return FaceEngine("buffalo_l")


db = DatabaseManager()

with st.container(border=True):
    col_filter, col_search = st.columns([1.4, 1.4])
    with col_filter:
        filter_tp = st.radio("Lọc theo thành phần:", ["Tất cả"] + THANH_PHAN_LIST, horizontal=True)
    with col_search:
        search_name = st.text_input("🔍 Tìm theo tên:", placeholder="Nhập tên thành viên...")

members = db.list_members(thanh_phan=None if filter_tp == "Tất cả" else filter_tp)
if search_name.strip():
    kw = search_name.strip().lower()
    members = [m for m in members if kw in m["ten"].lower()]

st.caption(f"Đang hiển thị **{len(members)}** thành viên.")

if not members:
    st.info("Không tìm thấy thành viên nào. Hãy vào trang **Thêm hình ảnh** để đăng ký mới.")
else:
    for m in members:
        tv_id = m["id"]
        photos = db.get_member_photos(tv_id)

        with st.container(border=True):
            col_info, col_actions = st.columns([2.6, 1.4])
            with col_info:
                st.markdown(
                    f"<div style='display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:4px;'>"
                    f"<span style='font-size:1.25rem;font-weight:700;color:#F8FAFC;'>{m['ten']}</span>"
                    f"{render_role_badge(m['thanh_phan'])}"
                    f"<span style='font-size:0.84rem;color:#94A3B8;'>· {len(photos)} ảnh nhận diện</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            with col_actions:
                b1, b2, b3 = st.columns(3)
                add_state_key = f"add_photo_{tv_id}"
                edit_state_key = f"edit_member_{tv_id}"
                if b1.button("➕ Ảnh", key=f"btn_add_p_{tv_id}", use_container_width=True):
                    st.session_state[add_state_key] = not st.session_state.get(add_state_key, False)
                if b2.button("✏️ Sửa", key=f"btn_edit_m_{tv_id}", use_container_width=True):
                    st.session_state[edit_state_key] = not st.session_state.get(edit_state_key, False)
                if b3.button("🗑️ Xóa", key=f"btn_del_m_{tv_id}", use_container_width=True):
                    st.session_state[f"confirm_del_{tv_id}"] = True

            if st.session_state.get(add_state_key, False):
                with st.form(f"form_add_photo_{tv_id}", clear_on_submit=True):
                    more_files = st.file_uploader(
                        f"Thêm ảnh mẫu mới cho {m['ten']}:",
                        type=["jpg", "jpeg", "png"],
                        accept_multiple_files=True,
                        key=f"uploader_{tv_id}",
                    )
                    btn_save_more = st.form_submit_button("💾 Lưu ảnh mới", type="primary")
                    if btn_save_more:
                        if not more_files:
                            st.warning("⚠️ Vui lòng chọn ít nhất 1 ảnh.")
                        else:
                            engine = get_face_engine()
                            with st.spinner("🤖 Đang trích xuất đặc trưng khuôn mặt..."):
                                saved_files, errors = save_member_photos(
                                    db, engine, tv_id, m["ten"], more_files, DATA_DIR
                                )
                            for e in errors:
                                st.warning(f"⚠️ {e}")
                            if saved_files:
                                st.session_state[add_state_key] = False
                                st.success(f"✅ Đã thêm {len(saved_files)} ảnh: {', '.join(saved_files)}")
                                st.rerun()

            if st.session_state.get(f"confirm_del_{tv_id}", False):
                st.warning(f"Bạn chắc chắn muốn xóa **{m['ten']}** ({m['thanh_phan']}) và toàn bộ ảnh nhận diện?")
                c_yes, c_no = st.columns([1, 1])
                if c_yes.button("✅ Xác nhận xóa", key=f"yes_del_{tv_id}", type="primary", use_container_width=True):
                    db.delete_member(tv_id)
                    st.session_state.pop(f"confirm_del_{tv_id}", None)
                    st.success(f"Đã xóa {m['ten']}.")
                    st.rerun()
                if c_no.button("Hủy", key=f"no_del_{tv_id}", use_container_width=True):
                    st.session_state[f"confirm_del_{tv_id}"] = False
                    st.rerun()

            if st.session_state.get(edit_state_key, False):
                with st.form(f"form_edit_{tv_id}"):
                    new_ten = st.text_input("Tên mới:", value=m["ten"])
                    new_tp = st.radio(
                        "Thành phần mới:",
                        THANH_PHAN_LIST,
                        index=THANH_PHAN_LIST.index(m["thanh_phan"])
                        if m["thanh_phan"] in THANH_PHAN_LIST
                        else 0,
                        horizontal=True,
                    )
                    save_edit = st.form_submit_button("💾 Lưu thay đổi", type="primary")
                    if save_edit:
                        try:
                            db.update_member(tv_id, new_ten, new_tp)
                            st.session_state[edit_state_key] = False
                            st.success("✅ Đã cập nhật thông tin thành viên!")
                            st.rerun()
                        except ValueError as err:
                            st.error(f"❌ {err}")

            if photos:
                img_cols = st.columns(min(len(photos), 5))
                for idx, p in enumerate(photos):
                    col = img_cols[idx % len(img_cols)]
                    path = p["image_path"]
                    with col:
                        if path and os.path.exists(path):
                            st.image(path, caption=os.path.basename(path), use_container_width=True)
                        else:
                            st.warning(f"Thiếu file: {os.path.basename(path or '')}")
                        if st.button("🗑️ Xóa ảnh", key=f"del_photo_{p['id']}", use_container_width=True):
                            db.delete_face(p["id"])
                            st.rerun()
            else:
                st.caption("Chưa có ảnh nhận diện nào.")
