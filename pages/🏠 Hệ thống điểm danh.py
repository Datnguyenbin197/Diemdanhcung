import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# Import 2 siêu chuyên gia chúng ta vừa tạo
from database import DatabaseManager
from camera_ai import FaceRecognizer

st.set_page_config(page_title="Điểm Danh", page_icon="🏠", layout="wide")
st.title("🏠 Trạng Thái Điểm Danh Hôm Nay")

# 1. LẤY GIỜ GIẤC TỪ TRANG CÀI ĐẶT
gio_vao = st.session_state.get('gio_vao', "07:00:00")
gio_chot = st.session_state.get('gio_chot', "07:15:00")
st.info(f"🕒 Đang áp dụng ca học: Đúng giờ (trước {gio_vao}) - Vắng mặt (sau {gio_chot})")

# 2. CÁC NÚT ĐIỀU KHIỂN
col_cam, col_btn = st.columns([1, 5])
with col_cam:
    if st.button("🎥 BẬT CAMERA ĐIỂM DANH", type="primary"):
        # Gọi Class AI ra làm việc và truyền giờ giấc vào
        he_thong_ai = FaceRecognizer()
        he_thong_ai.start_camera(gio_vao, gio_chot)
        st.success("✅ Đã đóng Camera. Vui lòng bấm Cập nhật thống kê!")
with col_btn:
    if st.button("🔄 Cập nhật bảng thống kê"):
        st.rerun()

st.markdown("---")

# 3. HIỂN THỊ THỐNG KÊ (Dùng Class DatabaseManager)
try:
    db = DatabaseManager()
    conn = db.connect()
    
    df_lop = pd.read_sql_query("SELECT DISTINCT ma_lop FROM SinhVien", conn)
    danh_sach_lop = df_lop['ma_lop'].tolist()
    
    if not danh_sach_lop:
        st.warning("Chưa có danh sách lớp! Vui lòng sang tab 'Quản Lý' để thêm.")
    else:
        lop_chon = st.selectbox("Chọn lớp để xem:", danh_sach_lop)
        ngay_hien_tai = datetime.now().strftime("%Y-%m-%d")
        gio_hien_tai = datetime.now().strftime("%H:%M:%S")
        
        df_sv_goc = pd.read_sql_query(f"SELECT ma_sv, ten_sv FROM SinhVien WHERE ma_lop='{lop_chon}'", conn)
        df_diem_danh = pd.read_sql_query(f"SELECT ma_sv, gio, trang_thai FROM DiemDanh WHERE ngay='{ngay_hien_tai}'", conn)
        conn.close()

        df_ket_qua = pd.merge(df_sv_goc, df_diem_danh, on='ma_sv', how='left')

        def chot_vang_mat(row):
            if pd.isna(row['trang_thai']):
                return "VANG MAT" if gio_hien_tai > gio_chot else "CHUA DIEM DANH"
            return row['trang_thai']

        df_ket_qua['trang_thai'] = df_ket_qua.apply(chot_vang_mat, axis=1)
        df_ket_qua['gio'] = df_ket_qua['gio'].fillna('--:--:--')

        # --- BỘ DỊCH TIẾNG VIỆT CHO BẢNG VÀ BIỂU ĐỒ ---
        tu_dien = {
            'DUNG GIO': 'Đúng giờ',
            'DI TRE': 'Đi trễ',
            'VANG MAT': 'Vắng mặt',
            'CHUA DIEM DANH': 'Chưa điểm danh',
            'HET GIO': 'Hết giờ'
        }
        # Dịch toàn bộ cột trạng thái sang tiếng Việt có dấu
        df_ket_qua['trang_thai'] = df_ket_qua['trang_thai'].map(tu_dien)

        # Hiển thị số liệu (Chú ý đã đổi tên điều kiện lọc theo tiếng Việt)
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Sĩ số", len(df_ket_qua))
        col2.metric("✅ Đúng giờ", len(df_ket_qua[df_ket_qua['trang_thai'] == 'Đúng giờ']))
        col3.metric("⚠️ Đi trễ", len(df_ket_qua[df_ket_qua['trang_thai'] == 'Đi trễ']))
        col4.metric("❌ Vắng mặt", len(df_ket_qua[df_ket_qua['trang_thai'] == 'Vắng mặt']))
        col5.metric("⏳ Chưa ĐD", len(df_ket_qua[df_ket_qua['trang_thai'] == 'Chưa điểm danh']))
        st.markdown("---")
        col_chart, col_table = st.columns([1, 1.5])
        
        with col_chart:
            df_bieu_do = df_ket_qua['trang_thai'].value_counts().reset_index()
            df_bieu_do.columns = ['trang_thai', 'so_luong']
            fig = px.pie(df_bieu_do, names='trang_thai', values='so_luong', color='trang_thai', hole=0.4)
            st.plotly_chart(fig, use_container_width=True)

        with col_table:
            df_ket_qua.columns = ['Mã SV', 'Họ và Tên', 'Giờ quét', 'Trạng thái']
            st.dataframe(df_ket_qua, use_container_width=True, height=400)
except Exception as e:
    st.error(f"Đã xảy ra lỗi: {e}")