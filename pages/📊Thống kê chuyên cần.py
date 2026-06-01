import streamlit as st
import pandas as pd
import sqlite3
from datetime import datetime

st.set_page_config(page_title="Báo Cáo Thống Kê", page_icon="📊", layout="wide")
st.title("📊 Báo Cáo Chuyên Cần")
st.markdown("---")

# 1. BỘ LỌC DỮ LIỆU
st.subheader("🔍 Bộ lọc tìm kiếm")
col1, col2 = st.columns(2)

try:
    conn = sqlite3.connect('diemdanh.db')
    df_lop = pd.read_sql_query("SELECT DISTINCT ma_lop FROM SinhVien", conn)
    danh_sach_lop = df_lop['ma_lop'].tolist()
except:
    danh_sach_lop = []

if not danh_sach_lop:
    st.warning("Chưa có danh sách lớp/sinh viên. Vui lòng qua trang Quản Lý để thêm.")
    st.stop()

with col1:
    lop_chon = st.selectbox("Chọn Lớp:", ["Tất cả các lớp"] + danh_sach_lop)

with col2:
    today = datetime.today()
    first_day = today.replace(day=1) # Lấy ngày mùng 1 của tháng hiện tại
    date_range = st.date_input("Khoảng thời gian:", [first_day, today])

if len(date_range) == 2:
    start_date, end_date = date_range
    
    # 2. TRUY VẤN DỮ LIỆU TỪ DB
    query_dd = f"SELECT * FROM DiemDanh WHERE ngay BETWEEN '{start_date}' AND '{end_date}'"
    df_diemdanh = pd.read_sql_query(query_dd, conn)
    
    query_sv = "SELECT ma_sv, ten_sv, ma_lop FROM SinhVien"
    if lop_chon != "Tất cả các lớp":
        query_sv += f" WHERE ma_lop='{lop_chon}'"
    df_sinhvien = pd.read_sql_query(query_sv, conn)
    
    conn.close()

    # 3. XỬ LÝ VÀ GỘP DỮ LIỆU
    if df_diemdanh.empty:
        st.info(f"Không có dữ liệu điểm danh nào từ {start_date} đến {end_date}.")
    else:
        # Gộp bảng
        df_full = pd.merge(df_diemdanh, df_sinhvien, on=['ma_sv', 'ma_lop'], how='inner')
        df_full = df_full[['ma_sv', 'ten_sv', 'ma_lop', 'ngay', 'gio', 'trang_thai']]
        df_full.columns = ['Mã SV', 'Họ Tên', 'Lớp', 'Ngày', 'Giờ', 'Trạng Thái']

        tu_dien_bc = {
            'DUNG GIO': 'Đúng giờ',
            'DI TRE': 'Đi trễ',
            'HET GIO': 'Hết giờ',
            'TU CHOI': 'Từ chối'
        }
        # Dịch dữ liệu trước khi thống kê
        df_full['Trạng Thái'] = df_full['Trạng Thái'].replace(tu_dien_bc)

        # Bảng thống kê tổng hợp (Bây giờ các cột tự động thành 'Đúng giờ', 'Đi trễ' rất đẹp)
        df_thong_ke = pd.crosstab(df_full['Mã SV'], df_full['Trạng Thái']).reset_index()
        df_thong_ke = pd.merge(df_sinhvien[['ma_sv', 'ten_sv', 'ma_lop']], df_thong_ke, left_on='ma_sv', right_on='Mã SV', how='left').fillna(0)
        df_thong_ke = df_thong_ke.drop('ma_sv', axis=1)
        
        cols_to_int = df_thong_ke.columns.drop(['ten_sv', 'ma_lop', 'Mã SV'])
        df_thong_ke[cols_to_int] = df_thong_ke[cols_to_int].astype(int)
        df_thong_ke.rename(columns={'ten_sv': 'Họ Tên', 'ma_lop': 'Lớp'}, inplace=True)

        # 4. HIỂN THỊ GIAO DIỆN
        st.markdown("---")
        st.subheader(f"📋 Bảng Thống Kê Tổng Hợp ({lop_chon})")
        st.dataframe(df_thong_ke, use_container_width=True)

        st.subheader("📝 Lịch Sử Quét Mặt Chi Tiết")
        st.dataframe(df_full, use_container_width=True, height=250)