import os
from dotenv import load_dotenv
from dataclasses import dataclass
from typing import List

load_dotenv()

@dataclass
class CameraConfig:
    camera_id: str
    name: str
    rtsp_url: str
    location: str
    is_entrance: bool = True
    is_exit: bool = False
    
@dataclass
class DetectionConfig:
    model_path: str = "models/yolov8n.pt"
    confidence_threshold: float = 0.5
    iou_threshold: float = 0.45
    target_classes: List[int] = None
    
    def __post_init__(self):
        if self.target_classes is None:
            self.target_classes = [0]
            
@dataclass
class TrackingConfig:
    max_age: int = 30
    min_hits: int = 3
    iou_threshold: float = 0.3
    
@dataclass
class AnalyticsConfig:
    staff_detection_zone: tuple = None
    entry_line_position: float = 0.3
    exit_line_position: float = 0.7
    dwell_time_threshold: int = 300
    
class Config:
    BASE_DIR =  os.path.dirname(os.path.abspath(__file__))
    DATA_DIR =  os.path.join(BASE_DIR, "--/data")
    MODELS_DIR = os.path.join(BASE_DIR, "../models")
    EXPORTS_DIR = os.path.join(DATA_DIR, "exports")
    
    DMSS_USERNAME = os.getenv("DMSS_USERNAME", "admin")
    DMSS_PASSWORD = os.getenv("DMSS_PASSWORD", "")
    CAMERA_1_IP = "192.168.1.4"  # From Step 1

    CAMERAS = [
        CameraConfig(
            camera_id="dmss_cam_001",
            name="Store Entrance",
            # Use the URL format that worked in test_dmss.py
            rtsp_url=f"rtsp://{DMSS_USERNAME}:{DMSS_PASSWORD}@{CAMERA_1_IP}:554/cam/realmonitor?channel=1&subtype=1",
            location="entrance",
            is_entrance=True
        ),
    ]
        
    DETECTION = DetectionConfig()
    TRACKING = TrackingConfig()
    ANALYTICS = AnalyticsConfig()
    
    FRAME_SKIP = 2
    VIDEO_RESOLUTION = (640, 480)
    
    EXPORT_INTERVAL = 3600
    
    @classmethod
    def validate(cls):
        os.makedirs(cls.DATA_DIR, exist_ok=True)
        os.makedirs(cls.MODELS_DIR, exist_ok=True)
        os.makedirs(cls.EXPORTS_DIR, exist_ok=True)
        
        if not cls.DMSS_PASSWORD:
            print("⚠️ Warning: DMSS_PASSWORD not set in .env file")
            
        return True

Config.validate()