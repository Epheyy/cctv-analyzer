import cv2
import time
import threading
from queue import Queue
from typing import Optional, Tuple
import numpy as np
from config import CameraConfig, Config

class CameraStream:
    def __init__(self, camera_config: CameraConfig):
        self.config = camera_config
        self.cap: Optional[cv2.VideoCapture] = None
        self.frame_queue = Queue(maxsize=30)
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.last_frame_time = time.time()
        self.fps = 0
        self.frame_count = 0
        
    def connect(self) -> bool:
        try:
            print(f"🔌 Connecting to {self.config.name}...")
    
            self.cap = cv2.VideoCapture(self.config.rtsp_url)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            ret, frame = self.cap.read()
            if not ret:
                print(f"❌ Failed to read from {self.config.name}")
                return False
            
            self.fps = self.cap.get(cv2.CAP_PROP_FPS)
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            print(f"✅ Connected to {self.config.name}")
            print(f"   Resolution: {width}x{height}, FPS: {self.fps}")
            
            return True
            
        except Exception as e:
            print(f"❌ Connection error for {self.config.name}: {e}")
            return False
    
    def start(self):
        if self.running:
            print(f"⚠️  Stream already running for {self.config.name}")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._read_frames, daemon=True)
        self.thread.start()
        print(f"▶️  Started stream for {self.config.name}")
    
    def _read_frames(self):
        frame_skip_counter = 0
        print(f"🎬 Frame reader thread started for {self.config.name}")
        
        while self.running:
            try:
                if self.cap is None or not self.cap.isOpened():
                    print(f"⚠️  Stream disconnected for {self.config.name}, reconnecting...")
                    time.sleep(5)
                    if not self.connect():
                        print(f"❌ Reconnection failed for {self.config.name}")
                        time.sleep(5)
                    continue
                
                ret, frame = self.cap.read()
                
                if not ret or frame is None:
                    print(f"⚠️  Failed to read frame from {self.config.name} (ret={ret})")
                    time.sleep(0.1)
                    continue
                
                frame_skip_counter += 1
                if frame_skip_counter % Config.FRAME_SKIP != 0:
                    continue
                
                frame = cv2.resize(frame, Config.VIDEO_RESOLUTION)
                
                if not self.frame_queue.full():
                    self.frame_queue.put({
                        'frame': frame,
                        'timestamp': time.time(),
                        'camera_id': self.config.camera_id,
                        'frame_number': self.frame_count
                    })
                    self.frame_count += 1
                    
                    if self.frame_count % 50 == 0:
                        print(f"📹 {self.config.name}: {self.frame_count} frames captured")
                else:
                    pass
                
                current_time = time.time()
                if current_time - self.last_frame_time > 1.0:
                    self.last_frame_time = current_time
                
            except Exception as e:
                print(f"❌ Error reading frame from {self.config.name}: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(1)
    
    def get_frame(self) -> Optional[dict]:
        if not self.frame_queue.empty():
            return self.frame_queue.get()
        return None
    
    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        if self.cap:
            self.cap.release()
        print(f"⏹️  Stopped stream for {self.config.name}")
    
    def is_alive(self) -> bool:
        return self.running and self.cap is not None and self.cap.isOpened()


class MultiCameraManager:
    def __init__(self):
        self.cameras: dict[str, CameraStream] = {}
    
    def add_camera(self, camera_config: CameraConfig) -> bool:
        try:
            stream = CameraStream(camera_config)
            if stream.connect():
                self.cameras[camera_config.camera_id] = stream
                stream.start()
                return True
            return False
        except Exception as e:
            print(f"❌ Error adding camera {camera_config.camera_id}: {e}")
            return False
    
    def add_cameras(self, camera_configs: list[CameraConfig]):
        for config in camera_configs:
            self.add_camera(config)
    
    def get_frames(self) -> dict[str, dict]:
        frames = {}
        for camera_id, stream in self.cameras.items():
            frame_data = stream.get_frame()
            if frame_data:
                frames[camera_id] = frame_data
        return frames
    
    def get_camera_stream(self, camera_id: str) -> Optional[CameraStream]:
        return self.cameras.get(camera_id)
    
    def stop_all(self):
        for stream in self.cameras.values():
            stream.stop()
        self.cameras.clear()
    
    def health_check(self) -> dict:
        status = {}
        for camera_id, stream in self.cameras.items():
            status[camera_id] = {
                'alive': stream.is_alive(),
                'frame_count': stream.frame_count,
                'queue_size': stream.frame_queue.qsize()
            }
        return status


# Utility functions for HIKVision API access
class HikVisionAPI:
    def __init__(self, ip: str, username: str, password: str):
        self.base_url = f"http://{ip}/ISAPI"
        self.auth = (username, password)
    
    def get_device_info(self) -> dict:
        import requests
        try:
            response = requests.get(
                f"{self.base_url}/System/deviceInfo",
                auth=self.auth,
                timeout=5
            )
            return {"success": True, "data": response.text}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_stream_channels(self) -> dict:
        import requests
        try:
            response = requests.get(
                f"{self.base_url}/Streaming/channels",
                auth=self.auth,
                timeout=5
            )
            return {"success": True, "data": response.text}
        except Exception as e:
            return {"success": False, "error": str(e)}