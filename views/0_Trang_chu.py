import io
import os
import zipfile
from datetime import date

import streamlit as st

from db.database import DatabaseManager, THANH_PHAN_LIST
from ui.theme import ROLE_STYLES, render_hero, render_stat_card


def build_backup_zip() -> bytes:
    """Nén cơ sở dữ liệu diemdanh.db và thư mục ảnh Data_khuonmat/ thành file .zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if os.path.exists("diemdanh.db"):
            zf.write("diemdanh.db", arcname="diemdanh.db")
        if os.path.isdir("Data_khuonmat"):
            for root, _, files in os.walk("Data_khuonmat"):
                for fname in files:
                    full_path = os.path.join(root, fname)
                    rel_path = os.path.relpath(full_path, ".")
                    zf.write(full_path, arcname=rel_path)
    return buf.getvalue()


render_hero(
    title="🙏 Điểm Danh Tham Gia Cúng Cầu Nguyện",
    subtitle="Quản lý danh sách thành viên, quét nhận diện khuôn mặt từ ảnh tập thể và tổng hợp chuyên cần theo tháng.",
    badge="InsightFace · SCRFD + ArcFace 512-d",
)

db = DatabaseManager()
today = date.today()
stats = db.get_stats(today.year, today.month)

col1, col2, col3 = st.columns(3)
with col1:
    render_stat_card("👥", "Tổng số thành viên", str(stats["total_members"]), accent="#F59E0B")
with col2:
    render_stat_card("🖼️", "Ảnh khuôn mặt AI đã học", str(stats["total_faces"]), accent="#38BDF8")
with col3:
    render_stat_card(
        "📅",
        f"Lượt tham gia tháng {today.month:02d}/{today.year}",
        str(stats["month_records"]),
        accent="#10B981",
    )

st.markdown("<div style='height: 1.2rem'></div>", unsafe_allow_html=True)
st.subheader("📌 Thống kê theo Thành phần")

tp_cols = st.columns(len(THANH_PHAN_LIST))
for idx, tp in enumerate(THANH_PHAN_LIST):
    members = db.list_members(thanh_phan=tp)
    style = ROLE_STYLES.get(tp, {"border": "#94A3B8", "icon": "👤"})
    with tp_cols[idx]:
        render_stat_card(style["icon"], tp, f"{len(members)} người", accent=style["border"])

st.markdown("<div style='height: 1.2rem'></div>", unsafe_allow_html=True)
st.subheader("🚀 Truy cập nhanh các chức năng")

nav_cols = st.columns(4)
with nav_cols[0]:
    with st.container(border=True):
        st.markdown("#### 📸 Điểm danh")
        st.caption("Tải ảnh buổi cúng lên để AI quét và ghi nhận người tham gia.")
        st.page_link("pages/1_📸_Điểm_danh.py", label="Mở trang Điểm danh →", use_container_width=True)
with nav_cols[1]:
    with st.container(border=True):
        st.markdown("#### 📅 Thời gian tham gia")
        st.caption("Xem bảng dấu tích theo tháng, chỉnh sửa trực tiếp và xuất file in.")
        st.page_link("pages/2_📅_Xem_thời_gian_tham_gia.py", label="Xem thống kê tháng →", use_container_width=True)
with nav_cols[2]:
    with st.container(border=True):
        st.markdown("#### 🖼️ Thêm hình ảnh")
        st.caption("Đăng ký thành viên và thêm nhiều ảnh mẫu cho AI nhận diện.")
        st.page_link("pages/3_🖼️_Thêm_hình_ảnh.py", label="Thêm ảnh mẫu →", use_container_width=True)
with nav_cols[3]:
    with st.container(border=True):
        st.markdown("#### 📋 Xem danh sách")
        st.caption("Xem toàn bộ thành viên, ảnh nhận diện và sửa hoặc xóa.")
        st.page_link("pages/4_📋_Xem_danh_sách.py", label="Quản lý danh sách →", use_container_width=True)

st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)
col_guide, col_backup = st.columns([2.2, 1])

with col_guide:
    st.subheader("🧭 Quy trình sử dụng")
    g_cols = st.columns(3)
    steps_info = [
        ("Bước 1", "🖼️ Thêm ảnh mẫu", "Nhập Tên, Thành phần và thêm 2–3 ảnh rõ mặt theo quy ước Ten_SoThuTuAnh."),
        ("Bước 2", "📸 Quét ảnh điểm danh", "Tải/chụp ảnh buổi cúng, kiểm tra lại danh sách và bấm lưu."),
        ("Bước 3", "📅 Theo dõi & In báo cáo", "Xem bảng tích ✓ theo tháng, sửa trực tiếp và xuất báo cáo in."),
    ]
    for col, (step, title, desc) in zip(g_cols, steps_info):
        with col:
            st.markdown(
                f"""
                <div class="guide-card">
                    <div class="guide-step">{step}</div>
                    <div class="guide-title">{title}</div>
                    <div class="guide-desc">{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

with col_backup:
    st.subheader("💾 Sao lưu dữ liệu")
    with st.container(border=True):
        st.caption("Tải về file `.zip` chứa toàn bộ cơ sở dữ liệu (`diemdanh.db`) và ảnh mẫu (`Data_khuonmat/`).")
        backup_bytes = build_backup_zip()
        st.download_button(
            label="📦 Tải bản sao lưu (.zip)",
            data=backup_bytes,
            file_name=f"Backup_DiemDanhCung_{today.strftime('%Y%m%d')}.zip",
            mime="application/zip",
            use_container_width=True,
        )
