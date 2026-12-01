from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from PIL import Image, ImageDraw, ImageFont


def _bbox_iou(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> float:
    """Tính tỷ lệ giao trên hợp (IoU) giữa 2 khung (x1, y1, x2, y2)."""
    ix1 = max(a[0], b[0])
    iy1 = max(a[1], b[1])
    ix2 = min(a[2], b[2])
    iy2 = min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = max(0, a[2] - a[0]) * max(0, a[3] - a[1])
    area_b = max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


class FaceEngine:
    """Bộ xử lý phát hiện và nhận diện khuôn mặt dùng InsightFace (SCRFD/RetinaFace + ArcFace)."""

    EMBEDDING_DIM = 512

    def __init__(self, model_name: str = "buffalo_l", det_size: Tuple[int, int] = (1024, 1024)):
        self.app = FaceAnalysis(name=model_name, providers=["CPUExecutionProvider"])
        self.app.prepare(ctx_id=-1, det_size=det_size)

    def _draw_label(
        self,
        img_pil: Image.Image,
        bbox: Tuple[int, int, int, int],
        label: str,
        color: Tuple[int, int, int],
        compact: bool = False,
    ) -> None:
        """Vẽ khung chữ nhật và nhãn tiếng Việt có dấu (hoặc số thứ tự gọn) lên ảnh PIL."""
        left, top, right, bottom = bbox
        draw = ImageDraw.Draw(img_pil)
        draw.rectangle([(left, top), (right, bottom)], outline=color, width=3)

        font_size = max(13, min(22, (right - left) // 6)) if not compact else max(13, min(18, (right - left) // 4))
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except OSError:
            font = ImageFont.load_default()

        text_bbox = draw.textbbox((0, 0), label, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]

        if compact:
            # Đặt nhãn nhỏ gọn ở góc trên-trái bên ngoài khung để tránh che mặt người phía dưới
            bg_top = max(0, top - text_h - 8)
            bg_bottom = bg_top + text_h + 8
            bg_right = left + text_w + 10
            draw.rectangle([(left, bg_top), (bg_right, bg_bottom)], fill=color)
            draw.text((left + 5, bg_top + 3), label, font=font, fill=(255, 255, 255))
        else:
            bg_top = bottom
            bg_bottom = bottom + text_h + 10
            bg_right = max(right, left + text_w + 12)
            draw.rectangle([(left, bg_top), (bg_right, bg_bottom)], fill=color)
            draw.text((left + 6, bg_top + 4), label, font=font, fill=(255, 255, 255))

    def _detect_with_optional_tiling(
        self, image_bgr: np.ndarray, deep_scan: bool
    ) -> List[Tuple[Tuple[int, int, int, int], np.ndarray, float]]:
        """
        Phát hiện khuôn mặt trên toàn ảnh; nếu bật `deep_scan`, cắt thêm 4 vùng chồng lấn
        để bắt rõ khuôn mặt nhỏ ở xa và gộp trùng bằng IoU.
        Trả về danh sách (bbox_xyxy, normed_embedding, det_score).
        """
        h, w = image_bgr.shape[:2]
        candidates: List[Tuple[Tuple[int, int, int, int], np.ndarray, float]] = []

        for face in self.app.get(image_bgr):
            x1, y1, x2, y2 = [int(v) for v in face.bbox]
            bbox = (max(0, x1), max(0, y1), min(w, x2), min(h, y2))
            score = float(getattr(face, "det_score", 1.0))
            candidates.append((bbox, np.asarray(face.normed_embedding, dtype=np.float64), score))

        if deep_scan and w >= 600 and h >= 600:
            mid_x, mid_y = w // 2, h // 2
            pad_x, pad_y = int(w * 0.12), int(h * 0.12)
            tiles = [
                (0, 0, min(w, mid_x + pad_x), min(h, mid_y + pad_y)),
                (max(0, mid_x - pad_x), 0, w, min(h, mid_y + pad_y)),
                (0, max(0, mid_y - pad_y), min(w, mid_x + pad_x), h),
                (max(0, mid_x - pad_x), max(0, mid_y - pad_y), w, h),
            ]
            for tx1, ty1, tx2, ty2 in tiles:
                crop = image_bgr[ty1:ty2, tx1:tx2]
                for face in self.app.get(crop):
                    fx1, fy1, fx2, fy2 = [int(v) for v in face.bbox]
                    bbox = (
                        max(0, tx1 + fx1),
                        max(0, ty1 + fy1),
                        min(w, tx1 + fx2),
                        min(h, ty1 + fy2),
                    )
                    score = float(getattr(face, "det_score", 1.0))
                    candidates.append((bbox, np.asarray(face.normed_embedding, dtype=np.float64), score))

        # Lọc trùng bằng IoU (ưu tiên det_score cao hơn)
        candidates.sort(key=lambda c: c[2], reverse=True)
        deduped: List[Tuple[Tuple[int, int, int, int], np.ndarray, float]] = []
        for item in candidates:
            if all(_bbox_iou(item[0], kept[0]) < 0.45 for kept in deduped):
                deduped.append(item)
        return deduped

    def extract_single_face_encoding(
        self, image_rgb: np.ndarray
    ) -> Tuple[Optional[np.ndarray], Optional[str]]:
        """Trích xuất vector đặc trưng 512 chiều (ArcFace) cho khuôn mặt lớn nhất trong ảnh."""
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        faces = self.app.get(image_bgr)
        if not faces:
            return None, "Không phát hiện thấy khuôn mặt nào trong ảnh."

        largest_face = max(
            faces,
            key=lambda f: max(0.0, float(f.bbox[2] - f.bbox[0])) * max(0.0, float(f.bbox[3] - f.bbox[1])),
        )
        emb = np.asarray(largest_face.normed_embedding, dtype=np.float64)
        norm = np.linalg.norm(emb)
        if norm == 0:
            return None, "Không thể trích xuất đặc trưng khuôn mặt từ ảnh này."
        return emb / norm, None

    def scan_image(
        self,
        image_rgb: np.ndarray,
        known_entries: List[Tuple[int, str, str, np.ndarray]],
        similarity_threshold: float = 0.40,
        deep_scan: bool = False,
        compact_labels: bool = False,
    ) -> Dict:
        """
        Quét toàn bộ khuôn mặt trong ảnh và đối chiếu bằng độ tương đồng Cosine (ArcFace).
        """
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        detections = self._detect_with_optional_tiling(image_bgr, deep_scan=deep_scan)
        img_pil = Image.fromarray(image_rgb.copy())

        if not detections:
            return {
                "annotated_image": np.array(img_pil),
                "recognized": [],
                "unknown_count": 0,
                "total_faces": 0,
            }

        valid_entries = [e for e in known_entries if len(e[3]) == self.EMBEDDING_DIM]
        if valid_entries:
            known_matrix = np.vstack([e[3] for e in valid_entries])
            norms = np.linalg.norm(known_matrix, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            known_matrix = known_matrix / norms
        else:
            known_matrix = None

        recognized_map: Dict[int, Dict] = {}
        unknown_count = 0
        tag_counter = 0

        # Sắp xếp từ trái qua phải, trên xuống dưới để đánh số #1, #2... tự nhiên
        detections.sort(key=lambda d: (d[0][1] // 60, d[0][0]))

        for bbox, emb_raw, _ in detections:
            norm = np.linalg.norm(emb_raw)
            emb = emb_raw / norm if norm > 0 else emb_raw

            if known_matrix is not None and norm > 0:
                similarities = known_matrix @ emb
                best_idx = int(np.argmax(similarities))
                best_sim = float(similarities[best_idx])

                if best_sim >= similarity_threshold:
                    tv_id, ten, thanh_phan, _ = valid_entries[best_idx]
                    tag_counter += 1
                    tag_str = f"#{tag_counter}"
                    label = tag_str if compact_labels else f"{ten} ({thanh_phan})"
                    self._draw_label(img_pil, bbox, label, (0, 165, 60), compact=compact_labels)

                    prev = recognized_map.get(tv_id)
                    if prev is None or best_sim > prev["similarity"]:
                        recognized_map[tv_id] = {
                            "id": tv_id,
                            "ten": ten,
                            "thanh_phan": thanh_phan,
                            "similarity": round(best_sim, 4),
                            "similarity_pct": round(max(0.0, min(100.0, best_sim * 100)), 1),
                            "tag": tag_str if compact_labels else "",
                        }
                    continue

            unknown_count += 1
            unknown_label = "?" if compact_labels else "Chưa nhận diện"
            self._draw_label(img_pil, bbox, unknown_label, (220, 40, 40), compact=compact_labels)

        recognized_list = sorted(
            recognized_map.values(),
            key=lambda x: (x["thanh_phan"], x["ten"]),
        )
        return {
            "annotated_image": np.array(img_pil),
            "recognized": recognized_list,
            "unknown_count": unknown_count,
            "total_faces": len(detections),
        }


def save_member_photos(
    db,
    engine: FaceEngine,
    tv_id: int,
    ten: str,
    images_input: list,
    data_dir: str = "Data_khuonmat",
) -> Tuple[List[str], List[str]]:
    """Lưu danh sách ảnh mẫu cho thành viên theo quy ước Ten_SoThuTuAnh.jpg và trích xuất vector."""
    import os
    from db.database import sanitize_filename_part

    os.makedirs(data_dir, exist_ok=True)
    next_idx = db.get_next_image_index(tv_id, ten, data_dir)
    safe_ten = sanitize_filename_part(ten)
    saved_files: List[str] = []
    errors: List[str] = []

    for img_file in images_input:
        pil_img = Image.open(img_file).convert("RGB")
        encoding, err_msg = engine.extract_single_face_encoding(np.array(pil_img))
        if encoding is None:
            errors.append(f"{getattr(img_file, 'name', 'Ảnh')}: {err_msg}")
            continue

        filename = f"{safe_ten}_{next_idx}.jpg"
        file_path = os.path.join(data_dir, filename)
        pil_img.save(file_path, format="JPEG")
        db.add_face(tv_id, file_path, encoding)
        saved_files.append(filename)
        next_idx += 1

    return saved_files, errors
