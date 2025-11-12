import cv2
import numpy as np
from typing import List, Dict, Tuple
from collections import defaultdict
from datetime import datetime
from tracker import Track
from config import Config

class EntryExitCounter:
    def __init__(self, frame_height: int, entry_line_ratio: float = 0.3, exit_line_ratio: float = 0.7):
        self.frame_height = frame_height
        self.entry_line = int(frame_height * entry_line_ratio)
        self.exit_line = int(frame_height * exit_line_ratio)
        
        self.tracks_crossed_entry = set()
        self.tracks_crossed_exit = set()
        
        self.entry_count = 0
        self.exit_count = 0
        self.customer_entry_count = 0
        self.customer_exit_count = 0
        self.staff_entry_count = 0
        self.staff_exit_count = 0
        
    def update(self, tracks: List[Track]):
        for track in tracks:
            if len(track.trajectory) < 2:
                continue
            
            track_id = track.track_id
            prev_y = track.trajectory[-2][1]
            curr_y = track.trajectory[-1][1]
            
            if (prev_y < self.entry_line <= curr_y and track_id not in self.tracks_crossed_entry):
                self.tracks_crossed_entry.add(track_id)
                self.entry_count += 1
                track.entered = True
                track.entry_time = track.last_seen
                
                if track.person_type == 'customer':
                    self.customer_entry_count += 1
                else:
                    self.staff_entry_count += 1
                    
            if (prev_y > self.exit_line >= curr_y and track_id not in self.tracks_crossed_exit):
                self.tracks_crossed_exit.add(track_id)
                self.exit_count += 1
                track.exited = True
                track.exit_time = track.last_seen
                
                if track.person_type == 'customer':
                    self.customer_exit_count += 1
                else:
                    self.staff_exit_count += 1
                    
    def get_counts(self) -> Dict[str, int]:
        return {
            'total_entries': self.entry_count,
            'total_exits': self.exit_count,
            'customer_entries': self.customer_entry_count,
            'customer_exits': self.customer_exit_count,
            'staff_entries': self.staff_entry_count,
            'staff_exits': self.staff_exit_count,
            'current_occupancy': self.entry_count - self.exit_count
        }
        
    def reset(self):
        self.tracks_crossed_entry.clear()
        self.tracks_crossed_exit.clear()
        self.entry_count = 0
        self.exit_count = 0
        self.customer_entry_count = 0
        self.customer_exit_count = 0
        self.staff_entry_count = 0
        self.staff_exit_count = 0
        
    def draw_lines(self, frame: np.ndarray) -> np.ndarray:
        frame_copy = frame.copy()
        height, width = frame.shape[:2]
        
        cv2.line(frame_copy, (0, self.entry_line), (width, self.entry_line), (0, 255, 0), 2)
        cv2.putText(frame_copy, "ENTRY", (10, self.entry_line - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        
        cv2.line(frame_copy, (0, self.exit_line), (width, self.exit_line), (0, 0, 255), 2)
        cv2.putText(frame_copy, "EXIT", (10, self.exit_line + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        return frame_copy

class RetailAnalytics:
    def __init__(self, camera_id: str):
        self.camera_id = camera_id
        self.hourly_data = defaultdict(lambda: {
            'entries': 0,
            'exits': 0,
            'customer_entries': 0,
            'customer_exits': 0,
            'staff_entries': 0,
            'staff_exits': 0,
            'avg_dwell_time': 0,
            'peak_occupancy': 0,
            'tracks': []
        })
        
        self.session_start = datetime.now()
        self.all_tracks = []
        
    def process_tracks(self, active_tracks: List[Track], completed_tracks: List[Track]):
        current_hour = datetime.now().strftime("%Y-%m-%d %H:00")
        
        for track in completed_tracks:
            if track not in self.all_tracks:
                self.all_tracks.append(track)
                
                if track.entered:
                    self.hourly_data[current_hour]['entries'] += 1
                    if track.person_type == 'customer':
                        self.hourly_data[current_hour]['customer_entries'] += 1
                    else:
                        self.hourly_data[current_hour]['staff_entries'] += 1
                        
                if track.exited:
                    self.hourly_data[current_hour]['exits'] += 1
                    if track.person_type == 'customer':
                        self.hourly_data[current_hour]['customer_exits'] += 1
                    else:
                        self.hourly_data[current_hour]['staff_exits'] += 1

                self.hourly_data[current_hour]['tracks'].append(track.get_state_dict())
                
        current_occupancy = len(active_tracks)
        if current_occupancy > self.hourly_data[current_hour]['peak_occupancy']:
            self.hourly_data[current_hour]['peak_occupancy'] = current_occupancy
            
    def calculate_dwell_time_statistics(self) -> Dict[str, float]:
        customer_dwell_times = [
            t.dwell_time for t in self.all_tracks
            if t.person_type == 'customer' and t.dwell_time > 0
        ]
        
        if not customer_dwell_times:
            return {
                'avg_dwell_time': 0,
                'min_dwell_time': 0,
                'max_dwell_time': 0,
                'median_dwell_time': 0
            }
            
        return {
            'avg_dwell_time': np.mean(customer_dwell_times),
            'min_dwell_time': np.min(customer_dwell_times),
            'max_dwell_time': np.max(customer_dwell_times),
            'median_dwell_time': np.median(customer_dwell_times)
        }
    
    def get_hourly_summary(self) -> Dict:
        return dict(self.hourly_data)
    
    def get_daily_summary(self) -> Dict:
        total_customer_entries = sum(
            data['customer_entries'] for data in self.hourly_data.values()
        )
        total_customer_exits = sum(
            data['customer_exits'] for data in self.hourly_data.values()
        )
        total_staff_entries = sum(
            data['staff_entries'] for data in self.hourly_data.values()
        )
        
        dwell_stats = self.calculate_dwell_time_statistics()
        
        return {
            'camera_id': self.camera_id,
            'date': datetime.now().strftime("%Y-%m-%d"),
            'session_start': self.session_start.isoformat(),
            'total_customer_entries': total_customer_entries,
            'total_customer_exits': total_customer_exits,
            'total_staff_entries': total_staff_entries,
            'total_tracks': len(self.all_tracks),
            'dwell_time_stats': dwell_stats,
            'hourly_breakdown': len(self.hourly_data)
        }
        
    def get_tracks_for_export(self) -> List[Dict]:
        export_data = []
        
        for track in self.all_tracks:
            track_data = track.get_state_dict()
            track_data.update({
                'camera_id': self.camera_id,
                'first_seen_datetime': datetime.fromtimestamp(track.first_seen).isoformat(),
                'last_seen_datetime': datetime.fromtimestamp(track.last_seen).isoformat()
            })
            export_data.append(track_data)
            
        return export_data
    
class VisualizationEngine:
    @staticmethod
    def draw_analytics_overlay(frame: np.ndarray, counts: Dict, active_tracks: int) -> np.ndarray:
        frame_copy = frame.copy()
        
        overlay = frame_copy.copy()
        cv2.rectangle(overlay, (10, 10), (300, 180), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.6, frame_copy, 0.4, 0, frame_copy)
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        color = (255, 255, 255)
        thickness = 1
        
        y_offset = 30
        line_height = 20
        
        texts = [
            f"Active Tracks: {active_tracks}",
            f"Customer IN: {counts.get('customer_entries', 0)}",
            f"Customer OUT: {counts.get('customer_exits', 0)}",
            f"Staff IN: {counts.get('staff_entries', 0)}",
            f"Staff OUT: {counts.get('staff_exits', 0)}",
            f"Current Occupancy: {counts.get('current_occupancy', 0)}"
            f"Timestamp: {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        for text in texts:
            cv2.putText(frame_copy, text, (20, y_offset), font, font_scale, color, thickness)
            y_offset += line_height
        
        return frame_copy
    
    @staticmethod
    def draw_tracks(frame: np.ndarray, tracks: List[Track]) -> np.ndarray:
        frame_copy = frame.copy()
        
        for track in tracks:
            
            x1, y1, x2, y2 = track.bbox
            
            color = (0, 255, 0) if track.person_type == 'customer' else (255, 0, 0)
            
            cv2.rectangle(frame_copy, (x1, y1), (x2, y2), color, 2)
            
            label = f"ID:{track.track_id} ({track.person_type})"
            cv2.putText(frame_copy, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            
            if len(track.trajectory) >1:
                points = np.array(track.trajectory, dtype=np.int32)
                cv2.polylines(frame_copy, [points], False, color, 2)
                
        return frame_copy