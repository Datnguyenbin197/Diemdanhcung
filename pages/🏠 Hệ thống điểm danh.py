import streamlit as st
import sqlite3
import pandas as pd
import os
from PIL import Image

st.set_page_config(page_title="Quản Lý Sinh Viên", page_icon="👨‍🎓", layout="wide")
st.title("👨‍🎓 Hệ Thống Nhập Liệu & Đăng Ký Khuôn Mặt")

# Tự động tạo thư mục chứa ảnh nếu lỡ bị xóa
if not os.path.exists('Data_KhuonMat'):
    os.makedirs('Data_KhuonMat')

col_form, col_data = st.columns([1, 1])

with col_form:
    st.subheader("📝 Nhập thông tin & Hình ảnh")
    with st.form("form_them_sv", clear_on_submit=True):
        ma_sv = st.text_input("Mã Sinh Viên (VD: 23IT050)")
        ten_sv = st.text_input("Họ và Tên Sinh Viên")
        ma_lop = st.text_input("Mã Lớp (VD: IT01)")

        st.markdown("📸 **Nguồn ảnh khuôn mặt:**")
        kieu_anh = st.radio("Chọn cách tải ảnh:", ["Bật Webcam chụp trực tiếp", "Tải file ảnh lên"], horizontal=True)
        
        anh_duoc_chon = None
        if kieu_anh == "Bật Webcam chụp trực tiếp":
            anh_duoc_chon = st.camera_input("Chụp ảnh chính diện")
        else:
            anh_duoc_chon = st.file_uploader("Tải ảnh rõ mặt", type=['jpg', 'jpeg', 'png'])

        btn_luu = st.form_submit_button("Lưu Sinh Viên & AI Học Khuôn Mặt", type="primary")

        # LOGIC XỬ LÝ KHI BẤM LƯU
        if btn_luu:
            if not ma_sv or not ten_sv or not ma_lop or not anh_duoc_chon:
                st.error("⚠️ Vui lòng điền đầy đủ thông tin và cung cấp hình ảnh!")
            else:
                try:
                    # 1. Lưu ảnh thẳng vào Data_KhuonMat
                    image = Image.open(anh_duoc_chon)
                    image = image.convert('RGB')
                    file_path = f"Data_KhuonMat/{ma_sv}_1.jpg"
                    image.save(file_path)

                    # 2. Ghi thông tin vào CSDL
                    conn = sqlite3.connect('diemdanh.db')
                    cursor = conn.cursor()
                    cursor.execute("INSERT OR REPLACE INTO SinhVien (ma_sv, ten_sv, ma_lop) VALUES (?, ?, ?)", 
                                   (ma_sv, ten_sv, ma_lop))
                    conn.commit()
                    conn.close()
                    
                    st.success(f"✅ Đã lưu hồ sơ và ảnh của {ten_sv}. Vui lòng ra 'Trang Chủ' bấm nút [Huấn luyện lại AI] để hệ thống cập nhật khuôn mặt mới!")
                except Exception as e:
                    st.error(f"❌ Lỗi khi lưu: {e}")

with col_data:
    st.subheader("📋 Danh sách Sinh viên hiện tại")
    if st.button("🔄 Làm mới danh sách"):
        st.rerun()
        
    try:
        conn = sqlite3.connect('diemdanh.db')
        df_danh_sach = pd.read_sql_query("SELECT ma_sv as 'Mã SV', ten_sv as 'Họ Tên', ma_lop as 'Lớp' FROM SinhVien", conn)
        conn.close()
        st.dataframe(df_danh_sach, use_container_width=True, height=500)
    except Exception as e:
        st.info("Chưa có dữ liệu hoặc lỗi kết nối.")