import calendar
import os
import re
import sqlite3
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

THANH_PHAN_LIST = ["Trưởng", "Thiếu sinh", "Thanh sinh"]


def sanitize_filename_part(name: str) -> str:
    """Chuẩn hóa tên thành phần hợp lệ để đặt tên file (giữ nguyên chữ cái có dấu)."""
    cleaned = re.sub(r'[\\/:*?"<>|]+', "", name.strip())
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned or "ThanhVien"


class DatabaseManager:
    """Quản lý cơ sở dữ liệu SQLite cho hệ thống điểm danh cúng cầu nguyện."""

    def __init__(self, db_name: str = "diemdanh.db"):
        self.db_name = db_name
        self.init_db()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_name, check_same_thread=False)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init_db(self) -> None:
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS ThanhVien (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ten TEXT NOT NULL,
                    thanh_phan TEXT NOT NULL,
                    UNIQUE(ten, thanh_phan)
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS KhuonMat (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    thanh_vien_id INTEGER NOT NULL,
                    image_path TEXT NOT NULL,
                    encoding BLOB NOT NULL,
                    FOREIGN KEY (thanh_vien_id) REFERENCES ThanhVien(id) ON DELETE CASCADE
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS ThamGiaCung (
                    thanh_vien_id INTEGER NOT NULL,
                    ngay TEXT NOT NULL,
                    ghi_chu TEXT,
                    PRIMARY KEY (thanh_vien_id, ngay),
                    FOREIGN KEY (thanh_vien_id) REFERENCES ThanhVien(id) ON DELETE CASCADE
                )
                """
            )
            conn.commit()

    def add_or_get_member(self, ten: str, thanh_phan: str) -> int:
        """Thêm thành viên mới hoặc lấy ID nếu đã tồn tại."""
        ten_clean = ten.strip()
        if not ten_clean:
            raise ValueError("Tên thành viên không được để trống.")
        if thanh_phan not in THANH_PHAN_LIST:
            raise ValueError(f"Thành phần không hợp lệ: {thanh_phan}")

        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM ThanhVien WHERE ten = ? AND thanh_phan = ?",
                (ten_clean, thanh_phan),
            )
            row = cursor.fetchone()
            if row:
                return int(row[0])

            cursor.execute(
                "INSERT INTO ThanhVien (ten, thanh_phan) VALUES (?, ?)",
                (ten_clean, thanh_phan),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def get_next_image_index(self, thanh_vien_id: int, ten: str, data_dir: str = "Data_khuonmat") -> int:
        """Tìm số thứ tự ảnh tiếp theo cho thành viên (Ten_1, Ten_2, ...)."""
        with self.connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM KhuonMat WHERE thanh_vien_id = ?",
                (thanh_vien_id,),
            )
            db_count = int(cursor.fetchone()[0])

        prefix = f"{sanitize_filename_part(ten)}_"
        max_idx = db_count
        if os.path.isdir(data_dir):
            for fname in os.listdir(data_dir):
                if fname.startswith(prefix):
                    stem = os.path.splitext(fname)[0]
                    suffix = stem[len(prefix) :]
                    if suffix.isdigit():
                        max_idx = max(max_idx, int(suffix))
        return max_idx + 1

    def add_face(self, thanh_vien_id: int, image_path: str, encoding: np.ndarray) -> None:
        """Lưu đường dẫn ảnh và vector đặc trưng khuôn mặt vào CSDL."""
        encoding_bytes = np.asarray(encoding, dtype=np.float64).tobytes()
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO KhuonMat (thanh_vien_id, image_path, encoding) VALUES (?, ?, ?)",
                (thanh_vien_id, image_path, encoding_bytes),
            )
            conn.commit()

    def list_members(self, thanh_phan: Optional[str] = None) -> List[Dict]:
        """Lấy danh sách thành viên kèm số lượng ảnh mẫu."""
        query = """
            SELECT tv.id, tv.ten, tv.thanh_phan, COUNT(km.id) AS so_anh
            FROM ThanhVien tv
            LEFT JOIN KhuonMat km ON km.thanh_vien_id = tv.id
        """
        params: Tuple = ()
        if thanh_phan:
            query += " WHERE tv.thanh_phan = ?"
            params = (thanh_phan,)
        query += " GROUP BY tv.id, tv.ten, tv.thanh_phan ORDER BY tv.thanh_phan, tv.ten"

        with self.connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            {
                "id": int(r[0]),
                "ten": r[1],
                "thanh_phan": r[2],
                "so_anh": int(r[3]),
            }
            for r in rows
        ]

    def delete_member(self, thanh_vien_id: int) -> None:
        """Xóa thành viên và các ảnh mẫu liên quan."""
        with self.connect() as conn:
            paths = conn.execute(
                "SELECT image_path FROM KhuonMat WHERE thanh_vien_id = ?",
                (thanh_vien_id,),
            ).fetchall()
            conn.execute("DELETE FROM ThanhVien WHERE id = ?", (thanh_vien_id,))
            conn.commit()

        for (path,) in paths:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass

    def get_member_photos(self, thanh_vien_id: int) -> List[Dict]:
        """Lấy danh sách ảnh nhận diện của một thành viên."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, image_path FROM KhuonMat WHERE thanh_vien_id = ? ORDER BY id",
                (thanh_vien_id,),
            ).fetchall()
        return [{"id": int(r[0]), "image_path": r[1]} for r in rows]

    def update_member(self, thanh_vien_id: int, new_ten: str, new_thanh_phan: str) -> None:
        """Cập nhật tên và thành phần của thành viên, đồng thời đổi tên file ảnh theo quy ước mới."""
        ten_clean = new_ten.strip()
        if not ten_clean:
            raise ValueError("Tên thành viên không được để trống.")
        if new_thanh_phan not in THANH_PHAN_LIST:
            raise ValueError(f"Thành phần không hợp lệ: {new_thanh_phan}")

        with self.connect() as conn:
            dup = conn.execute(
                "SELECT id FROM ThanhVien WHERE ten = ? AND thanh_phan = ? AND id != ?",
                (ten_clean, new_thanh_phan, thanh_vien_id),
            ).fetchone()
            if dup:
                raise ValueError(f"Đã tồn tại thành viên '{ten_clean}' trong thành phần '{new_thanh_phan}'.")

            conn.execute(
                "UPDATE ThanhVien SET ten = ?, thanh_phan = ? WHERE id = ?",
                (ten_clean, new_thanh_phan, thanh_vien_id),
            )
            photos = conn.execute(
                "SELECT id, image_path FROM KhuonMat WHERE thanh_vien_id = ? ORDER BY id",
                (thanh_vien_id,),
            ).fetchall()

            safe_ten = sanitize_filename_part(ten_clean)
            for idx, (km_id, old_path) in enumerate(photos, start=1):
                if old_path and os.path.exists(old_path):
                    folder = os.path.dirname(old_path)
                    ext = os.path.splitext(old_path)[1] or ".jpg"
                    new_path = os.path.join(folder, f"{safe_ten}_{idx}{ext}")
                    if os.path.abspath(old_path) != os.path.abspath(new_path):
                        if not os.path.exists(new_path):
                            os.rename(old_path, new_path)
                            conn.execute(
                                "UPDATE KhuonMat SET image_path = ? WHERE id = ?",
                                (new_path, km_id),
                            )
            conn.commit()

    def delete_face(self, khuon_mat_id: int) -> None:
        """Xóa một ảnh khuôn mặt cụ thể của thành viên."""
        with self.connect() as conn:
            row = conn.execute(
                "SELECT image_path FROM KhuonMat WHERE id = ?",
                (khuon_mat_id,),
            ).fetchone()
            conn.execute("DELETE FROM KhuonMat WHERE id = ?", (khuon_mat_id,))
            conn.commit()

        if row and row[0] and os.path.exists(row[0]):
            try:
                os.remove(row[0])
            except OSError:
                pass

    def get_all_encodings(self) -> List[Tuple[int, str, str, np.ndarray]]:
        """Trả về danh sách (thanh_vien_id, ten, thanh_phan, encoding) để nhận diện."""
        query = """
            SELECT tv.id, tv.ten, tv.thanh_phan, km.encoding
            FROM KhuonMat km
            JOIN ThanhVien tv ON tv.id = km.thanh_vien_id
        """
        with self.connect() as conn:
            rows = conn.execute(query).fetchall()
        return [
            (int(r[0]), r[1], r[2], np.frombuffer(r[3], dtype=np.float64))
            for r in rows
        ]

    def sync_encodings_with_engine(self, engine) -> int:
        """Tự động cập nhật lại các vector cũ (khác 512 chiều) sang vector InsightFace từ ảnh gốc."""
        from PIL import Image

        with self.connect() as conn:
            rows = conn.execute("SELECT id, image_path, encoding FROM KhuonMat").fetchall()
            updated = 0
            for km_id, img_path, enc_blob in rows:
                vec = np.frombuffer(enc_blob, dtype=np.float64)
                if len(vec) != engine.EMBEDDING_DIM and img_path and os.path.exists(img_path):
                    pil_img = Image.open(img_path).convert("RGB")
                    new_vec, err = engine.extract_single_face_encoding(np.array(pil_img))
                    if new_vec is not None:
                        conn.execute(
                            "UPDATE KhuonMat SET encoding = ? WHERE id = ?",
                            (np.asarray(new_vec, dtype=np.float64).tobytes(), km_id),
                        )
                        updated += 1
            if updated:
                conn.commit()
        return updated

    def mark_attendance(
        self, thanh_vien_ids: List[int], ngay: str, ghi_chu: str = "AI quét ảnh"
    ) -> int:
        """Ghi nhận điểm danh cho danh sách thành viên vào ngày cụ thể."""
        if not thanh_vien_ids:
            return 0
        with self.connect() as conn:
            cursor = conn.cursor()
            inserted = 0
            for tv_id in set(thanh_vien_ids):
                cursor.execute(
                    """
                    INSERT OR IGNORE INTO ThamGiaCung (thanh_vien_id, ngay, ghi_chu)
                    VALUES (?, ?, ?)
                    """,
                    (tv_id, ngay, ghi_chu),
                )
                inserted += cursor.rowcount
            conn.commit()
        return inserted

    def set_attendance(
        self, thanh_vien_id: int, ngay: str, present: bool, ghi_chu: str = "Chỉnh sửa thủ công"
    ) -> None:
        """Thêm hoặc xóa điểm danh của 1 thành viên vào 1 ngày (chỉnh sửa trực tiếp)."""
        with self.connect() as conn:
            if present:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO ThamGiaCung (thanh_vien_id, ngay, ghi_chu)
                    VALUES (?, ?, ?)
                    """,
                    (thanh_vien_id, ngay, ghi_chu),
                )
            else:
                conn.execute(
                    "DELETE FROM ThamGiaCung WHERE thanh_vien_id = ? AND ngay = ?",
                    (thanh_vien_id, ngay),
                )
            conn.commit()

    def get_monthly_attendance(
        self, year: int, month: int, thanh_phan: str
    ) -> Tuple[List[Dict], Dict[int, Set[int]]]:
        """Lấy danh sách thành viên và các ngày đã tham gia trong tháng theo thành phần."""
        members = self.list_members(thanh_phan=thanh_phan)
        days_in_month = calendar.monthrange(year, month)[1]
        start_date = f"{year:04d}-{month:02d}-01"
        end_date = f"{year:04d}-{month:02d}-{days_in_month:02d}"

        query = """
            SELECT tgc.thanh_vien_id, tgc.ngay
            FROM ThamGiaCung tgc
            JOIN ThanhVien tv ON tv.id = tgc.thanh_vien_id
            WHERE tv.thanh_phan = ? AND tgc.ngay BETWEEN ? AND ?
        """
        with self.connect() as conn:
            rows = conn.execute(query, (thanh_phan, start_date, end_date)).fetchall()

        attended: Dict[int, Set[int]] = {}
        for tv_id, ngay_str in rows:
            day_num = int(ngay_str.split("-")[2])
            attended.setdefault(int(tv_id), set()).add(day_num)
        return members, attended

    def get_monthly_summary_by_component(
        self, year: int, month: int
    ) -> Dict[str, List[Dict]]:
        """Tổng hợp số lần tham gia trực cúng trong tháng theo từng thành phần."""
        summary: Dict[str, List[Dict]] = {}
        for tp in THANH_PHAN_LIST:
            members, attended = self.get_monthly_attendance(year, month, tp)
            summary[tp] = [
                {
                    "ten": m["ten"],
                    "so_lan": len(attended.get(m["id"], set())),
                }
                for m in members
            ]
        return summary

    def get_stats(self, year: int, month: int) -> Dict[str, int]:
        """Lấy thông số tổng quan cho trang chủ."""
        days_in_month = calendar.monthrange(year, month)[1]
        start_date = f"{year:04d}-{month:02d}-01"
        end_date = f"{year:04d}-{month:02d}-{days_in_month:02d}"
        with self.connect() as conn:
            total_members = int(conn.execute("SELECT COUNT(*) FROM ThanhVien").fetchone()[0])
            total_faces = int(conn.execute("SELECT COUNT(*) FROM KhuonMat").fetchone()[0])
            month_records = int(
                conn.execute(
                    "SELECT COUNT(*) FROM ThamGiaCung WHERE ngay BETWEEN ? AND ?",
                    (start_date, end_date),
                ).fetchone()[0]
            )
        return {
            "total_members": total_members,
            "total_faces": total_faces,
            "month_records": month_records,
        }
