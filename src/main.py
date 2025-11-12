import cv2
import time
import sys
import argparse
from datetime import datetime
from pathlib import Path

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config, CameraConfig
from camera_handler import MultiCameraManager, CameraStream
from detector import PersonDetector, StaffDetector
from tracker import PersonTracker
from analytics import EntryExitCounter, RetailAnalytics, VisualizationEngine
from exporter import DataExporter, ReportGenerator

class CCTVAnalyzer:
    def __init__(self, camera_configs: list[CameraConfig], 
                 staff_zone: tuple = None,
                 display: bool = True):
        
        print("=" * 60)
        print("🎥 CCTV ANALYZER - Retail Analytics System")
        print("=" * 60)
        
        self.camera_manager = MultiCameraManager()
        self.detector = PersonDetector()
        self.staff_detector = StaffDetector(staff_zone)
        
        self.trackers = {}
        self.counters = {}
        self.analytics = {}
        
        for config in camera_configs:
            print(f"\n📹 Setting up camera: {config.name}")
            if self.camera_manager.add_camera(config):
                self.trackers[config.camera_id] = PersonTracker(
                    max_age=Config.TRACKING.max_age,
                    min_hits=Config.TRACKING.min_hits,
                    iou_threshold=Config.TRACKING.iou_threshold
                )
                self.counters[config.camera_id] = EntryExitCounter(
                    Config.VIDEO_RESOLUTION[1],
                    Config.ANALYTICS.entry_line_position,
                    Config.ANALYTICS.exit_line_position
                )
                self.analytics[config.camera_id] = RetailAnalytics(config.camera_id)
        
        self.display = display
        self.running = False
        self.exporter = DataExporter()
        
        self.total_frames_processed = 0
        self.fps = 0
        self.last_fps_time = time.time()
        self.last_export_time = time.time()
        
        print("\n✅ CCTV Analyzer initialized successfully!")
        print(f"   Cameras active: {len(self.trackers)}")
        print(f"   Detection model: {Config.DETECTION.model_path}")
        print(f"   Export directory: {Config.EXPORTS_DIR}\n")
    
    def process_frame(self, camera_id: str, frame_data: dict):
        frame = frame_data['frame']
        timestamp = frame_data['timestamp']
        
        
        detections = self.detector.detect(frame)
        
        customers, staff = self.staff_detector.classify_detections(
            detections, frame.shape[:2]
        )
        all_detections = customers + staff
        
        tracker = self.trackers[camera_id]
        active_tracks = tracker.update(all_detections, timestamp)
        
        counter = self.counters[camera_id]
        counter.update(active_tracks)
        
        analytics = self.analytics[camera_id]
        completed_tracks = tracker.get_completed_tracks()
        analytics.process_tracks(active_tracks, completed_tracks)
        
        if self.display:
            display_frame = frame.copy()
            
            display_frame = counter.draw_lines(display_frame)
            
            if self.staff_detector.staff_zone:
                display_frame = StaffDetector.draw_staff_zone(
                    display_frame, self.staff_detector.staff_zone
                )
            
            display_frame = VisualizationEngine.draw_tracks(display_frame, active_tracks)
            
            counts = counter.get_counts()
            display_frame = VisualizationEngine.draw_analytics_overlay(
                display_frame, counts, len(active_tracks)
            )
            
            cv2.imshow(f"CCTV Analyzer - {camera_id}", display_frame)
        
        return active_tracks, completed_tracks
        
        return active_tracks, completed_tracks
    
    def run(self, duration: int = None):
        """
        Run the analyzer
        
        Args:
            duration: Run duration in seconds (None = indefinite)
        """
        self.running = True
        start_time = time.time()
        frame_times = []
        frames_received_count = 0
        no_frame_warnings = 0
        
        print("▶️  Starting analysis...\n")
        print("Press 'q' to quit, 'e' to export data, 's' to print stats\n")
        
        print("⏳ Waiting for camera streams to stabilize...")
        time.sleep(2)
        
        try:
            while self.running:
                loop_start = time.time()
                
                if duration and (time.time() - start_time) > duration:
                    print(f"\n⏱️  Duration limit reached ({duration}s)")
                    break
                
                frames = self.camera_manager.get_frames()
                
                if not frames:
                    no_frame_warnings += 1
                    if no_frame_warnings % 100 == 0:
                        print(f"⚠️  No frames received yet... (waiting {no_frame_warnings/10:.0f}s)")
                        health = self.camera_manager.health_check()
                        for cam_id, status in health.items():
                            print(f"   Camera {cam_id}: alive={status['alive']}, frames={status['frame_count']}, queue={status['queue_size']}")
                    time.sleep(0.01)
                    continue
                
                if no_frame_warnings > 0 and frames_received_count == 0:
                    print("✅ Frames are now being received!\n")
                no_frame_warnings = 0
                frames_received_count += 1
                
                for camera_id, frame_data in frames.items():
                    self.process_frame(camera_id, frame_data)
                    self.total_frames_processed += 1
                
                frame_times.append(time.time() - loop_start)
                if len(frame_times) > 30:
                    frame_times.pop(0)
                if frame_times:
                    self.fps = 1.0 / (sum(frame_times) / len(frame_times))
                
                if self.total_frames_processed % 100 == 0:
                    print(f"📊 Processed {self.total_frames_processed} frames | FPS: {self.fps:.1f}")
                
                if time.time() - self.last_export_time > Config.EXPORT_INTERVAL:
                    self.export_all_data()
                    self.last_export_time = time.time()
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\n🛑 Quit requested by user")
                    break
                elif key == ord('e'):
                    print("\n💾 Manual export triggered...")
                    self.export_all_data()
                elif key == ord('s'):
                    self.print_statistics()
        
        except KeyboardInterrupt:
            print("\n\n⚠️  Interrupted by user (Ctrl+C)")
        
        finally:
            self.stop()
    
    def export_all_data(self):
        """Export data from all cameras"""
        print("\n" + "=" * 60)
        print("📤 EXPORTING DATA")
        print("=" * 60)
        
        for camera_id, analytics in self.analytics.items():
            print(f"\n📹 Camera: {camera_id}")
            
            exported_files = self.exporter.export_all(
                analytics,
                filename_prefix=f"{camera_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            
            daily_summary = analytics.get_daily_summary()
            ReportGenerator.save_text_report(daily_summary)
        
        print("\n✅ Export complete!")
        print("=" * 60 + "\n")
    
    def print_statistics(self):
        """Print current statistics"""
        print("\n" + "=" * 60)
        print("📊 CURRENT STATISTICS")
        print("=" * 60)
        
        for camera_id in self.analytics.keys():
            print(f"\n📹 Camera: {camera_id}")
            
            counts = self.counters[camera_id].get_counts()
            print(f"   Customer IN:  {counts['customer_entries']}")
            print(f"   Customer OUT: {counts['customer_exits']}")
            print(f"   Staff IN:     {counts['staff_entries']}")
            print(f"   Occupancy:    {counts['current_occupancy']}")
            
            tracker_stats = self.trackers[camera_id].get_statistics()
            print(f"   Active tracks: {tracker_stats['active_tracks']}")
            print(f"   Total tracks:  {tracker_stats['total_tracks_created']}")
        
        print(f"\n⚡ Processing FPS: {self.fps:.1f}")
        print(f"🎞️  Total frames processed: {self.total_frames_processed}")
        print("=" * 60 + "\n")
    
    def stop(self):
        """Stop the analyzer"""
        print("\n🛑 Stopping analyzer...")
        
        self.running = False
        
        self.camera_manager.stop_all()
        
        if self.display:
            cv2.destroyAllWindows()
        
        print("\n💾 Performing final data export...")
        self.export_all_data()
        
        self.print_statistics()
        
        print("✅ CCTV Analyzer stopped successfully")
        print("=" * 60)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='CCTV Analyzer - Retail Analytics')
    parser.add_argument('--duration', type=int, help='Run duration in seconds')
    parser.add_argument('--no-display', action='store_true', help='Disable video display')
    parser.add_argument('--staff-zone', type=str, help='Staff zone as "x1,y1,x2,y2"')
    args = parser.parse_args()
    
    staff_zone = None
    if args.staff_zone:
        try:
            coords = [int(x) for x in args.staff_zone.split(',')]
            if len(coords) == 4:
                staff_zone = tuple(coords)
        except:
            print("⚠️  Invalid staff zone format. Use: x1,y1,x2,y2")
    
    analyzer = CCTVAnalyzer(
        camera_configs=Config.CAMERAS,
        staff_zone=staff_zone,
        display=not args.no_display
    )
    
    analyzer.run(duration=args.duration)


if __name__ == "__main__":
    main()