import pandas as pd
import os
from datetime import datetime
from typing import List, Dict
from config import Config

class DataExporter:
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or Config.EXPORTS_DIR
        os.makedirs(self.output_dir, exist_ok=True)
        
    def export_tracks(self, tracks_data: List[Dict], filename: str = None) -> str:
        if not tracks_data:
            print("⚠️  No track data to export.")
            return None
        
        df = pd.DataFrame(tracks_data)
        
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"tracks_{timestamp}.csv"
            
        filepath = os.path.join(self.output_dir, filename)
        df.to_csv(filepath, index=False)
        
        print(f"✅  Exported {len(tracks_data)} tracks to {filepath}")
        return filepath
    
    def export_hourly_summary(self, hourly_data: Dict, filename: str = None) -> str:
        if not hourly_data:
            print("⚠️  No hourly data to export.")
            return None
        
        records = []
        for hour, data in hourly_data.items():
            record = {
                'hour': hour,
                'total_entries': data['entries'],
                'total_exits': data['exits'],
                'customer_entries': data['customer_entries'],
                'customer_exits': data['customer_exits'],
                'staff_entries': data['staff_entries'],
                'staff_exits': data['staff_exits'],
                'peak_occupancy': data['peak_occupancy'],
                'avg_dwell_time': data['avg_dwell_time']
            }
            records.append(record)
            
        df = pd.DataFrame(records)
        df = df.sort_values(by='hour')
        
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"hourly_summary_{timestamp}.csv"
            
        filepath = os.path.join(self.output_dir, filename)
        df.to_csv(filepath, index=False)
        
        print(f"✅  Exported hourly summary to: {filepath}")
        return filepath
    
    def export_daily_summary(self, daily_data: Dict, filename: str = None) -> str:
        summary_data ={
            'Date': [daily_data['date']],
            'Camera ID': [daily_data['camera_id']],
            'Session Start': [daily_data['session_start']],
            'Total Customer Entries': [daily_data['total_customer_entries']],
            'Total Customer Exits': [daily_data['total_customer_exits']],
            'Total Staff Entries': [daily_data['total_staff_entries']],
            'Total Tracks': [daily_data['total_tracks']],
            'Avg Dwell Time (s)': [daily_data['dwell_time_stats']['avg_dwell_time']],
            'Min Dwell Time (s)': [daily_data['dwell_time_stats']['min_dwell_time']],
            'Max Dwell Time (s)': [daily_data['dwell_time_stats']['max_dwell_time']],
            'Median Dwell Time (s)': [daily_data['dwell_time_stats']['median_dwell_time']],
        }
        
        df = pd.DataFrame(summary_data)
        
        if filename is None:
            filename = f"daily_summary_{daily_data['date']}.csv"
            
        filepath = os.path.join(self.output_dir, filename)
        df.to_csv(filepath, index=False)
        
        print(f"✅  Exported daily summary to: {filepath}")
        return filepath
    
    def export_all(self, analytics, filename_prefix: str = None) -> Dict[str, str]:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        prefix = filename_prefix or f"export_{timestamp}"
        
        exported_files = {}
        
        tracks_data = analytics.get_tracks_for_export()
        if tracks_data:
            tracks_file = self.export_tracks(
                tracks_data,
                f"{prefix}_tracks.csv"
            )
            exported_files['tracks'] = tracks_file
            
        hourly_data = analytics.get_hourly_summary()
        if hourly_data:
            hourly_file = self.export_hourly_summary(
                hourly_data,
                f"{prefix}_hourly_summary.csv"
            )
            exported_files['hourly_summary'] = hourly_file
            
        daily_data = analytics.get_daily_summary()
        if daily_data:
            daily_file = self.export_daily_summary(
                daily_data,
                f"{prefix}_daily_summary.csv"
            )
            exported_files['daily_summary'] = daily_file
            
        print(f"\n✅  Exported {len(exported_files)} files:")
        for file_type, filepath in exported_files.items():
            print(f"   {file_type}: {filepath}")
            
        return exported_files
    
    @staticmethod
    def generate_excel_report(csv_files: Dict[str, str], output_file: str = None):
        try:
            if output_file is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_file = os.path.join(Config.EXPORTS_DIR, f"report_{timestamp}.xlsx")
                
            with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                for sheet_name, csv_file in csv_files.items():
                    if csv_file and os.path.exists(csv_file):
                        df = pd.read_csv(csv_file)
                        df.to_excel(writer, sheet_name=sheet_name, index=False)
                        
            print(f"✅  Generated Excel report: {output_file}")
            return output_file
        
        except ImportError:
            print("⚠️  openpyxl is not installed. Please install it to generate Excel reports.")
            return None
        except Exception as e:
            print(f"❌  Failed to generate Excel report: {e}")
            return None
        
class ReportGenerator:
    @staticmethod
    def generate_text_report(daily_summary: Dict) -> str:
        report = []
        report.append("=" * 60)
        report.append("RETAIL ANALYTICS DAILY REPORT")
        report.append("=" * 60)
        report.append(f"\nDate: {daily_summary['date']}")
        report.append(f"Camera ID: {daily_summary['camera_id']}")
        report.append(f"Session Start: {daily_summary['session_start']}")
        report.append("\n" + "-" * 60)
        report.append("TRAFFIC SUMMARY")
        report.append("-" * 60)
        report.append(f"Total Customer Entries: {daily_summary['total_customer_entries']}")
        report.append(f"Total Customer Exits: {daily_summary['total_customer_exits']}")
        report.append(f"Total Staff Entries: {daily_summary['total_staff_entries']}")
        report.append(f"Total Tracks Recorded: {daily_summary['total_tracks']}")
        report.append("\n" + "-" * 60)
        report.append("DWELL TIME ANALYSIS (in seconds)")
        report.append("-" * 60)
        stats = daily_summary['dwell_time_stats']
        report.append(f"Average Dwell Time: {stats['avg_dwell_time']:.2f} seconds ({stats['avg_dwell_time']/60:.2f} minutes)")
        report.append(f"Minimum Dwell Time: {stats['min_dwell_time']:.2f} seconds)")
        report.append(f"Maximum Dwell Time: {stats['max_dwell_time']:.2f} seconds)")
        report.append(f"Median Dwell Time: {stats['median_dwell_time']:.2f} seconds)")
        report.append("\n" + "=" * 60)
        report.append(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 60)
        
        return "\n".join(report)
    
    @staticmethod
    def save_text_report(daily_summary: Dict, filename: str = None) -> str:
        report_text = ReportGenerator.generate_text_report(daily_summary)
        
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"report_{timestamp}.txt"
            
        filepath = os.path.join(Config.EXPORTS_DIR, filename)
        
        with open(filepath, 'w') as f:
            f.write(report_text)
            
        print(f"✅  Saved text report to: {filepath}")
        return filepath
                