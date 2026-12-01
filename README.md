# 🙏 Hệ Thống Điểm Danh Tham Gia Cúng Cầu Nguyện

---

## 1. Các ứng dụng / công cụ cần chuẩn bị

1. **Python 3.11** (64-bit)
   - Tải tại: https://www.python.org/downloads/windows/ (khi cài nhớ tích chọn **`Add python.exe to PATH`**).
   - Hoặc cài nhanh qua PowerShell:
     ```powershell
     winget install Python.Python.3.11
     ```
2. **Trình duyệt Web** (Chrome, Edge, Firefox...) để mở giao diện web sau khi chạy.
3. **Kết nối Internet** (chỉ cần ở lần cài đặt và chạy đầu tiên để tải thư viện và gói mô hình AI `buffalo_l`).

---

## 2. Các bước cài đặt thư viện (Chỉ làm 1 lần đầu)

Mở **PowerShell** tại thư mục dự án (`D:\DoAn-Diemdanh`) và chạy lần lượt từng lệnh sau:

### Bước 1: Tạo môi trường ảo `.venv` bằng Python 3.11
```powershell
py -3.11 -m venv .venv
```

### Bước 2: Kích hoạt môi trường ảo
```powershell
.\.venv\Scripts\Activate.ps1
```
*(Nếu PowerShell báo lỗi chặn chạy script, chạy lệnh sau rồi kích hoạt lại: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

### Bước 3: Cài đặt các thư viện cần thiết
```powershell
python -m pip install -r requirements.txt
```

---

## 3. Hướng dẫn chạy ứng dụng

### ▶️ Chạy lần đầu (sau khi vừa cài thư viện xong)
Nếu đang ở trong `.venv` (đầu dòng có chữ `(.venv)`), chỉ cần chạy:
```powershell
python -m streamlit run app.py
```
- Lần đầu khởi chạy và vào mục **Điểm danh** hoặc **Thêm hình ảnh**, hệ thống sẽ tự động tải gói mô hình nhận diện khuôn mặt **InsightFace (`buffalo_l`)** (khoảng ~280 MB).
- Sau khi chạy, trình duyệt sẽ tự mở địa chỉ `http://localhost:8501`.

### 🔁 Chạy ở các lần sau (khi mở lại máy / mở lại PowerShell)
Mở PowerShell tại thư mục `D:\DoAn-Diemdanh` và chạy 2 lệnh:
```powershell
.\.venv\Scripts\Activate.ps1
python -m streamlit run app.py
```

### ⏹️ Tắt ứng dụng khi dùng xong
- Tại cửa sổ PowerShell đang chạy, bấm **`Ctrl + C`** để dừng server.
