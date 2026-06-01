import streamlit as st
import pandas as pd
import os
from datetime import datetime # Thêm thư viện thời gian
from database import DatabaseManager
from camera_ai import FaceRecognizer

st.set_page_config(page_title="Trung Tâm Điều Khiển AI", page_icon="🚀", layout="wide")

st.title("🚀 Hệ Thống Quản Trị Điểm Danh AI")
st.markdown("---")

# --- SIDEBAR: CÀI ĐẶT CA HỌC ---
st.sidebar.header("⚙️ Cài đặt ca học")
if 'gio_vao' not in st.session_state: st.session_state['gio_vao'] = "22:00:00"
if 'gio_chot' not in st.session_state: st.session_state['gio_chot'] = "22:20:00"

st.session_state['gio_vao'] = st.sidebar.text_input("Giờ vào lớp (VD: 22:00:00):", st.session_state['gio_vao'])
st.session_state['gio_chot'] = st.sidebar.text_input("Giờ chốt sổ (VD: 22:20:00):", st.session_state['gio_chot'])

# --- MAIN DASHBOARD ---
col_stats, col_ai = st.columns([2, 1])

with col_stats:
    st.subheader("📊 Thông số hệ thống")
    try:
        db = DatabaseManager()
        conn = db.connect()
        total_sv = pd.read_sql_query("SELECT COUNT(*) as count FROM SinhVien", conn).iloc[0]['count']
        total_lops = pd.read_sql_query("SELECT COUNT(DISTINCT ma_lop) as count FROM SinhVien", conn).iloc[0]['count']
        
        c1, c2 = st.columns(2)
        c1.metric("Tổng sinh viên quản lý", total_sv)
        c2.metric("Số lượng lớp học", total_lops)

        conn.close()
    except Exception as e:
        st.info("Chưa có dữ liệu sinh viên trong Database.")

with col_ai:
    st.subheader("🧠 Trạng thái AI")
    if os.path.exists("trained_data.pkl"):
        st.success("✅ AI: Đã sẵn sàng nhận diện")
    else:
        st.warning("⚠️ AI: Chưa học khuôn mặt")
    
    if st.button("🔄 HUẤN LUYỆN LẠI AI", type="primary", use_container_width=True):
        with st.spinner("YOLO đang quét và trích xuất đặc trưng..."):
            fr = FaceRecognizer()
            count = fr.train_ai()
            st.success(f"Đã học xong {count} khuôn mặt!")
            st.balloons()