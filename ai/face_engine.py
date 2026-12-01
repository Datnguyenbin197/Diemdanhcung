import os
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from PIL import Image, ImageDraw, ImageFont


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
    ) -> None:
        """Vẽ khung chữ nhật và nhãn tiếng Việt có dấu lên ảnh PIL."""
        left, top, right, bottom = bbox
        draw = ImageDraw.Draw(img_pil)
        draw.rectangle([(left, top), (right, bottom)], outline=color, width=3)

        font_size = max(14, min(24, (right - left) // 7))
        try:
            font = ImageFont.truetype("arial.ttf", font_size)
        except OSError:
            font = ImageFont.load_default()

        text_bbox = draw.textbbox((0, 0), label, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]

        bg_top = bottom
        bg_bottom = bottom + text_h + 10
        bg_right = max(right, left + text_w + 12)
        draw.rectangle([(left, bg_top), (bg_right, bg_bottom)], fill=color)
        draw.text((left + 6, bg_top + 4), label, font=font, fill=(255, 255, 255))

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
    ) -> Dict:
        """
        Quét toàn bộ khuôn mặt trong ảnh và đối chiếu bằng độ tương đồng Cosine (ArcFace).
        `similarity_threshold` cao hơn = khắt khe hơn (khuyến nghị 0.35 - 0.50).
        """
        image_bgr = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2BGR)
        faces = self.app.get(image_bgr)
        img_pil = Image.fromarray(image_rgb.copy())
        h, w = image_rgb.shape[:2]

        if not faces:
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

        for face in faces:
            x1, y1, x2, y2 = [int(v) for v in face.bbox]
            bbox = (max(0, x1), max(0, y1), min(w, x2), min(h, y2))

            emb = np.asarray(face.normed_embedding, dtype=np.float64)
            norm = np.linalg.norm(emb)
            if norm > 0:
                emb = emb / norm

            if known_matrix is not None and norm > 0:
                similarities = known_matrix @ emb
                best_idx = int(np.argmax(similarities))
                best_sim = float(similarities[best_idx])

                if best_sim >= similarity_threshold:
                    tv_id, ten, thanh_phan, _ = valid_entries[best_idx]
                    label = f"{ten} ({thanh_phan})"
                    self._draw_label(img_pil, bbox, label, (0, 165, 60))

                    prev = recognized_map.get(tv_id)
                    if prev is None or best_sim > prev["similarity"]:
                        recognized_map[tv_id] = {
                            "id": tv_id,
                            "ten": ten,
                            "thanh_phan": thanh_phan,
                            "similarity": round(best_sim, 4),
                        }
                    continue

            unknown_count += 1
            self._draw_label(img_pil, bbox, "Chưa nhận diện", (220, 40, 40))

        recognized_list = sorted(
            recognized_map.values(),
            key=lambda x: (x["thanh_phan"], x["ten"]),
        )
        return {
            "annotated_image": np.array(img_pil),
            "recognized": recognized_list,
            "unknown_count": unknown_count,
            "total_faces": len(faces),
        }
