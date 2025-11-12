import numpy as np
from typing import List, Dict, Tuple
from collections import defaultdict
import time

class Track:
    def __init__(self, track_id: int, detection: dict, timestamp: float):
        self.track_id = track_id
        self.bbox = detection['bbox']
        self.center = detection['center']
        self.confidence = detection['confidence']
        self.person_type = detection.get('type', 'customer')
        
        self.first_seen = timestamp
        self.last_seen = timestamp
        self.frames_since_update = 0
        self.total_frames = 1
        
        self.trajectory = [self.center]
        self.direction = None
        
        self.entered = False
        self.exited = False
        self.entry_time = None
        self.exit_time = None
        
        self.dwell_time = 0
    
    def update(self, detection: dict, timestamp: float):
        self.bbox = detection['bbox']
        old_center = self.center
        self.center = detection['center']
        self.confidence = detection['confidence']
        self.last_seen = timestamp
        self.frames_since_update = 0
        self.total_frames += 1
        
        self.trajectory.append(self.center)
        if len(self.trajectory) > 50:
            self.trajectory.pop(0)
        
        if len(self.trajectory) >= 2:
            dx = self.center[0] - old_center[0]
            dy = self.center[1] - old_center[1]
            self.direction = (dx, dy)
        
        self.dwell_time = timestamp - self.first_seen
    
    def mark_inactive(self):
        self.frames_since_update += 1
    
    def is_lost(self, max_age: int = 30) -> bool:
        return self.frames_since_update > max_age
    
    def get_state_dict(self) -> dict:
        return {
            'track_id': self.track_id,
            'bbox': self.bbox,
            'center': self.center,
            'confidence': self.confidence,
            'person_type': self.person_type,
            'first_seen': self.first_seen,
            'last_seen': self.last_seen,
            'dwell_time': self.dwell_time,
            'entered': self.entered,
            'exited': self.exited,
            'entry_time': self.entry_time,
            'exit_time': self.exit_time,
            'trajectory_length': len(self.trajectory)
        }


class PersonTracker:
    def __init__(self, max_age: int = 30, min_hits: int = 3, iou_threshold: float = 0.3):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        
        self.tracks: Dict[int, Track] = {}
        self.next_track_id = 1
        self.completed_tracks: List[Track] = []
    
    def update(self, detections: List[dict], timestamp: float) -> List[Track]:
        if not self.tracks:
            for det in detections:
                track = Track(self.next_track_id, det, timestamp)
                self.tracks[self.next_track_id] = track
                self.next_track_id += 1
            return list(self.tracks.values())
        
        matched_tracks, unmatched_detections, unmatched_tracks = self._match_detections_to_tracks(
            detections, list(self.tracks.values())
        )
        
        for track_id, det in matched_tracks:
            self.tracks[track_id].update(det, timestamp)
        
        for track_id in unmatched_tracks:
            self.tracks[track_id].mark_inactive()
        
        for det in unmatched_detections:
            track = Track(self.next_track_id, det, timestamp)
            self.tracks[self.next_track_id] = track
            self.next_track_id += 1
        
        lost_track_ids = [
            track_id for track_id, track in self.tracks.items()
            if track.is_lost(self.max_age)
        ]
        
        for track_id in lost_track_ids:
            track = self.tracks.pop(track_id)
            # Only keep tracks that were confirmed (minimum hits)
            if track.total_frames >= self.min_hits:
                self.completed_tracks.append(track)
        
        return list(self.tracks.values())
    
    def _match_detections_to_tracks(self, detections: List[dict], tracks: List[Track]) -> Tuple[List, List, List]:
        if not detections or not tracks:
            return [], detections, [t.track_id for t in tracks]
        
        iou_matrix = np.zeros((len(detections), len(tracks)))
        
        for d_idx, det in enumerate(detections):
            for t_idx, track in enumerate(tracks):
                iou_matrix[d_idx, t_idx] = self._calculate_iou(
                    det['bbox'], track.bbox
                )
        
        matched_tracks = []
        unmatched_det_indices = set(range(len(detections)))
        unmatched_track_ids = set([t.track_id for t in tracks])
        
        while True:
            max_iou = iou_matrix.max()
            if max_iou < self.iou_threshold:
                break
            
            d_idx, t_idx = np.unravel_index(iou_matrix.argmax(), iou_matrix.shape)
            
            track_id = tracks[t_idx].track_id
            matched_tracks.append((track_id, detections[d_idx]))
            
            unmatched_det_indices.discard(d_idx)
            unmatched_track_ids.discard(track_id)
            
            iou_matrix[d_idx, :] = 0
            iou_matrix[:, t_idx] = 0
        
        unmatched_detections = [detections[i] for i in unmatched_det_indices]
        
        return matched_tracks, unmatched_detections, list(unmatched_track_ids)
    
    @staticmethod
    def _calculate_iou(bbox1: List[int], bbox2: List[int]) -> float:
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2
        
        x_inter_min = max(x1_min, x2_min)
        y_inter_min = max(y1_min, y2_min)
        x_inter_max = min(x1_max, x2_max)
        y_inter_max = min(y1_max, y2_max)
        
        if x_inter_max < x_inter_min or y_inter_max < y_inter_min:
            return 0.0
        
        intersection = (x_inter_max - x_inter_min) * (y_inter_max - y_inter_min)
        
        area1 = (x1_max - x1_min) * (y1_max - y1_min)
        area2 = (x2_max - x2_min) * (y2_max - y2_min)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    def get_active_tracks(self) -> List[Track]:
        return [t for t in self.tracks.values() if t.total_frames >= self.min_hits]
    
    def get_completed_tracks(self) -> List[Track]:
        completed = self.completed_tracks.copy()
        self.completed_tracks.clear()
        return completed
    
    def reset(self):
        self.tracks.clear()
        self.completed_tracks.clear()
        self.next_track_id = 1
    
    def get_statistics(self) -> dict:
        return {
            'active_tracks': len(self.tracks),
            'completed_tracks': len(self.completed_tracks),
            'total_tracks_created': self.next_track_id - 1
        }