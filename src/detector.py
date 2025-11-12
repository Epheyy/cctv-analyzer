import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Tuple
from config import Config

class PersonDetector:
    
    def __init__(self):
        print("🧠 Loading AI model...")
        
        self.model = YOLO(Config.DETECTION.model_path)
        
        self.class_names = self.model.names

        print(f"✅ Model loaded: {Config.DETECTION.model_path}")
        print(f"   - Target classes: {[self.class_names[i] for i in Config.DETECTION.target_classes]}")
        
    def detect(self, frame: np.ndarray) -> List[dict]:
        results = self.model(
            frame,
            conf=Config.DETECTION.confidence_threshold,
            iou=Config.DETECTION.iou_threshold,
            classes=Config.DETECTION.target_classes,
            verbose=False
        )[0]
        
        detections = []
        
        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            
            confidence = float(box.conf[0].cpu().numpy())
            class_id = int(box.cls[0].cpu().numpy())
            class_name = self.class_names[class_id]
            
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)
            
            detection = {
                'bbox': (int(x1), int(y1), int(x2), int(y2)),
                'confidence': confidence,
                'class_id': class_id,
                'class_name': class_name,
                'center': (cx, cy)
            }
            
            detections.append(detection)
            
        return detections
    
    def detect_batch(self, frames: List[np.ndarray]) -> List[List[dict]]:
        results = self.model(
            frames,
            conf=Config.DETECTION.confidence_threshold,
            iou=Config.DETECTION.iou_threshold,
            classes=Config.DETECTION.target_classes,
            verbose=False
        )
        
        all_detections = []
        for result in results:
            frame_detections = []
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                class_name = self.class_names[class_id]
                cx = int((x1 + x2) / 2)
                cy = int((y1 + y2) / 2)
                
                detection = {
                    'bbox': (int(x1), int(y1), int(x2), int(y2)),
                    'confidence': confidence,
                    'class_id': class_id,
                    'class_name': class_name,
                    'center': (cx, cy)
                }
                frame_detections.append(detection)
                
            all_detections.append(frame_detections)
            
        return all_detections
    
    @staticmethod
    def draw_detections(frame: np.ndarray, detections: List[dict], color: Tuple[int, int, int] = (0, 255, 0)) -> np.ndarray:
        frame_copy = frame.copy()
        
        for det in detections:
            x1, y1, x2, y2 = det['bbox']
            confidence = det['confidence']
            class_name = det['class_name']
            
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)
            
            label = f"{class_name}: {confidence:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            
            cv2.rectangle(
                frame_copy,
                (x1, y1 - label_size[1] - 10),
                (x1 + label_size[0], y1),
                color,
                -1
            )
            
            cv2.putText(
                frame_copy,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )
            
            cx, cy = det['center']
            cv2.circle(frame_copy, (cx, cy), 4, (0, 0, 255), -1)
            
        return frame_copy
    
    @staticmethod
    def is_in_zone(detection: dict, zone: Tuple[int, int, int, int]) -> bool:
        cx, cy = detection['center']
        x1, y1, x2, y2 = zone
        return x1 <= cx <= x2 and y1 <= cy <= y2
    
class StaffDetector:
    def __init__(self, staff_zone: Tuple[int, int, int, int] = None):
        self.staff_zone = staff_zone
        
    def is_staff(self, detection: dict, frame_shape: Tuple[int, int]) -> bool:
        if self.staff_zone is None:
            return False
        return PersonDetector.is_in_zone(detection, self.staff_zone)
    
    def classify_detections(self, detections: List[dict], frame_shape: Tuple[int, int]) -> Tuple[List[dict], List[dict]]:
        customers = []
        staff = []
        
        for det in detections:
            if self.is_staff(det, frame_shape):
                det['type'] = 'staff'
                staff.append(det)
            else:
                det['type'] = 'customer'
                customers.append(det)
                
        return customers, staff
    
    def set_staff_zone(self, zone: Tuple[int, int, int, int]):
        self.staff_zone = zone
        
    @staticmethod
    def draw_staff_zone(frame: np.ndarray, zone: Tuple[int, int, int, int]) -> np.ndarray:
        frame_copy = frame.copy()
        x1, y1, x2, y2 = zone
        
        overlay = frame_copy.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), (0, 0, 255), -1)
        cv2.addWeighted(overlay, 0.3, frame_copy, 0.7, 0, frame_copy)
        
        cv2.rectangle(frame_copy, (x1, y1), (x2, y2), (0, 0, 255), 2)
        
        cv2.putText(
            frame_copy,
            "Staff Zone",
            (x1 + 10, y1 + 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )
        
        return frame_copy