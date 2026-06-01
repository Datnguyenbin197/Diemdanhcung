import sqlite3
from datetime import datetime
import pandas as pd

class DatabaseManager:
    def __init__(self, db_name='diemdanh.db'):
        self.db_name = db_name
        self.init_db()

    def connect(self):
        return sqlite3.connect(self.db_name, check_same_thread=False)

    def init_db(self):
        conn = self.connect()
        cursor = conn.cursor()
        # Bảng danh sách gốc
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS SinhVien (
            ma_sv TEXT PRIMARY KEY,
            ten_sv TEXT,
            ma_lop TEXT
        )''')
        # Bảng điểm danh
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS DiemDanh (
            ma_sv TEXT,
            ma_lop TEXT,
            ngay TEXT,
            gio TEXT,
            trang_thai TEXT,
            PRIMARY KEY (ma_sv, ngay)
        )''')
        conn.commit()
        conn.close()

    def ghi_diem_danh(self, ma_sv, gio_vao, gio_chot):
        if ma_sv == "NGUOI LA": 
            return "TU CHOI"
        
        conn = self.connect()
        cursor = conn.cursor()
        ngay_hien_tai = datetime.now().strftime("%Y-%m-%d")
        gio_hien_tai = datetime.now().strftime("%H:%M:%S")

        cursor.execute("SELECT trang_thai FROM DiemDanh WHERE ma_sv=? AND ngay=?", (ma_sv, ngay_hien_tai))
        record = cursor.fetchone()

        if record is None:
            # Tìm mã lớp
            cursor.execute("SELECT ma_lop FROM SinhVien WHERE ma_sv=?", (ma_sv,))
            lop_info = cursor.fetchone()
            ma_lop = lop_info[0] if lop_info else "KHONG RO"

            # Logic thời gian LINH HOẠT (Nhận từ Web)
            if gio_hien_tai <= gio_vao: trang_thai = "DUNG GIO"
            elif gio_hien_tai <= gio_chot: trang_thai = "DI TRE"
            else: trang_thai = "HET GIO"
            
            if trang_thai != "HET GIO":
                cursor.execute("INSERT INTO DiemDanh (ma_sv, ma_lop, ngay, gio, trang_thai) VALUES (?, ?, ?, ?, ?)",
                               (ma_sv, ma_lop, ngay_hien_tai, gio_hien_tai, trang_thai))
                conn.commit()
            conn.close()
            return trang_thai
        else:
            conn.close()
            return record[0]