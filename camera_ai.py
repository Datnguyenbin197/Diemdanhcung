import cv2
import face_recognition
import os
import numpy as np
import pickle
import pathlib  
import platform      
from ultralytics import YOLO
from database import DatabaseManager
from PIL import Image, ImageDraw, ImageFont # <-- THÊM THƯ VIỆN VẼ TIẾNG VIỆT

# --- BỘ LỌC ĐÁNH LỪA WINDOWS ---
if platform.system() == 'Windows':
    pathlib.PosixPath = pathlib.WindowsPath

class FaceRecognizer:
    def __init__(self, data_path='Data_KhuonMat', tolerance=0.45):
        self.data_path = data_path
        self.tolerance = tolerance
        self.encodeListKnown = []
        self.classNames = []
        self.db = DatabaseManager()
        
        # --- KẾT NỐI MÔ HÌNH YOLO FACE ---
        self.yolo_model_path = "yolov8n-face.pt"
        if not os.path.exists(self.yolo_model_path):
            raise Exception("❌ Không tìm thấy file yolov8n-face.pt! Vui lòng tải tay và bỏ vào thư mục dự án.")
            
        print("🚀 Khởi động não bộ YOLOv8...")
        self.face_detector = YOLO(self.yolo_model_path)
        
        # Tải dữ liệu AI đã train
        self.load_trained_data()

    def ve_chu_tieng_viet(self, img, text, pos, text_color, font_size=20):
        """Hàm thần thánh giúp in tiếng Việt có dấu lên Camera OpenCV"""
        img_pil = Image.fromarray(img)
        draw = ImageDraw.Draw(img_pil)
        try:
            # Lấy font chữ mặc định của Windows
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()
            
        draw.text(pos, text, font=font, fill=text_color)
        return np.array(img_pil)

    def train_ai(self):
        self.encodeListKnown = []
        self.classNames = []
        myList = os.listdir(self.data_path)
        
        for cl in myList:
            curImg = cv2.imread(f'{self.data_path}/{cl}')
            if curImg is not None:
                imgRGB = cv2.cvtColor(curImg, cv2.COLOR_BGR2RGB)
                results = self.face_detector(curImg, stream=True, verbose=False)
                face_locations = []
                
                for r in results:
                    for box in r.boxes:
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        face_locations.append((y1, x2, y2, x1))
                
                if face_locations:
                    encodes = face_recognition.face_encodings(imgRGB, [face_locations[0]])
                    if len(encodes) > 0:
                        self.encodeListKnown.append(encodes[0])
                        self.classNames.append(os.path.splitext(cl)[0].split('_')[0])
                        
        with open("trained_data.pkl", "wb") as f:
            pickle.dump((self.encodeListKnown, self.classNames), f)
        return len(self.classNames)

    def load_trained_data(self):
        if os.path.exists("trained_data.pkl"):
            with open("trained_data.pkl", "rb") as f:
                self.encodeListKnown, self.classNames = pickle.load(f)
            return True
        return False

    def start_camera(self, gio_vao, gio_chot):
        if not self.encodeListKnown:
            print("⚠️ AI chưa được huấn luyện! Đang tự động train...")
            self.train_ai()

        cap = cv2.VideoCapture(0)
        print("🎥 Camera AI YOLOv8 Đang Chạy...")
        
        while True:
            success, img = cap.read()
            if not success: break
            
            imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            results = self.face_detector(img, stream=True, verbose=False)
            face_locations = []
            
            for r in results:
                for box in r.boxes:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    face_locations.append((y1, x2, y2, x1))

            if len(face_locations) > 0:
                encodesCurFrame = face_recognition.face_encodings(imgRGB, face_locations)

                for encodeFace, faceLoc in zip(encodesCurFrame, face_locations):
                    matches = face_recognition.compare_faces(self.encodeListKnown, encodeFace, tolerance=self.tolerance)
                    faceDis = face_recognition.face_distance(self.encodeListKnown, encodeFace)
                    top, right, bottom, left = faceLoc
                    
                    if True in matches:
                        matchIndex = np.argmin(faceDis)
                        name = self.classNames[matchIndex].upper()
                        # Lưu vào DB không dấu
                        trang_thai_db = self.db.ghi_diem_danh(name, gio_vao, gio_chot)
                        
                        # Chuyển đổi sang Tiếng Việt có dấu để hiển thị
                        if trang_thai_db == "DUNG GIO":
                            trang_thai_vi = "ĐÚNG GIỜ"
                            color = (0, 255, 0)
                        elif trang_thai_db == "DI TRE":
                            trang_thai_vi = "ĐI TRỄ"
                            color = (0, 165, 255)
                        else:
                            trang_thai_vi = "HẾT GIỜ"
                            color = (0, 0, 255)
                    else:
                        name = "NGƯỜI LẠ"
                        trang_thai_vi = "TỪ CHỐI"
                        color = (0, 0, 255)

                    # 1. Vẽ khung vuông
                    cv2.rectangle(img, (left, top), (right, bottom), color, 2)
                    cv2.rectangle(img, (left, bottom), (right, bottom + 35), color, cv2.FILLED)
                    
                    # 2. Dùng hàm xịn sò để in tiếng Việt
                    text_hien_thi = f"{name} - {trang_thai_vi}"
                    img = self.ve_chu_tieng_viet(img, text_hien_thi, (left + 5, bottom + 5), (255, 255, 255), 20)

            cv2.imshow('He Thong Diem Danh AI', img)
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            
        cap.release()
        cv2.destroyAllWindows()