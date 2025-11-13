import cv2
import sys
import time
from dotenv import load_dotenv
import os

load_dotenv()

def test_rtsp_connection(rtsp_url: str, duration: int = 10):
    print("=" * 70)
    print("🔌 CAMERA CONNECTION TEST")
    print("=" * 70)
    print(f"\nTesting RTSP URL: {rtsp_url}")
    print(f"Duration: {duration} seconds")
    print("\nAttempting to connect...")
    
    cap = cv2.VideoCapture(rtsp_url)
    
    if not cap.isOpened():
        print("❌ Failed to connect to the camera. Please check the RTSP URL and your network connection.")
        print("\nTroubleshooting Tips:")
        print("1. Verify the RTSP URL is correct.")
        print("2. Ensure the camera is powered on and connected to the network.")
        print("3. Check for firewall or network restrictions.")
        print("4. Test the URL with a media player like VLC.")
        print("5. Check if RTSP port (554) is open and accessible.")
        return False
    
    print("✅ Successfully connected to the camera!")
    
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    print(f"\n📹 Stream Information:")
    print(f"Resolution: {width}x{height}")
    print(f"FPS: {fps}")

    print(f"\n▶️  Reading frames for {duration} seconds... ")
    print("   Press 'q' to quit early")
    
    start_time = time.time()
    frame_count = 0
    
    try:
        while (time.time() - start_time) < duration:
            ret, frame = cap.read()
            
            if not ret:
                print("❌ Failed to read frame from the camera.")
                continue
            
            frame_count += 1
            cv2.imshow("Camera Test - Press 'q' to Quit", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("\n❌ Test interrupted by user.")
                break
            
            if frame_count % 30 == 0:
                elapsed = time.time() - start_time
                print(f"   Frames received: {frame_count} | Elapsed time: {int(elapsed)}s")
        
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user.")
        
    finally:
        cap.release()
        cv2.destroyAllWindows()
        
    elapsed = time.time() - start_time
    actual_fps = frame_count / elapsed if elapsed > 0 else 0
    
    print("\n" + "=" * 70)
    print("📊 TEST RESULTS")
    print("=" * 70)
    print(f"✅ Total Frames Received: {frame_count}")
    print(f"⏱️ Total Time Elapsed: {int(elapsed)} seconds")
    print(f"📈 Average FPS: {actual_fps:.2f}")
    
    if frame_count > 0:
        print("✅ Camera connection and frame retrieval successful!")
        return True
    else:
        print("❌ No frames received. Please check the camera and RTSP URL.")
        return False
    
def build_rtsp_url():
    print("=" * 70)
    print("🔧 BUILD RTSP URL")
    print("=" * 70)
    
    username = os.getenv("HIKVISION_USERNAME", "")
    password = os.getenv("HIKVISION_PASSWORD", "")
    
    if not username:
        username = input("\nEnter camera username [admin]: ").strip() or "admin"
    else:
        print(f"\nUsername from .env: {username}")
        
    if not password:
        password = input("Enter camera password: ").strip()
    else:
        print("Password retrieved from .env: ********")
        
    print("\nEnter camera details:")
    camera_ip = input("Camera IP address [192.168.1.64]: ").strip() or "192.168.1.64"
    port = input("RTSP port [554]: ").strip() or "554"
    
    print("\nChannel options:")
    print("1. 101 - Main Stream (high quality)")
    print("2. 102 - Sub Stream (lower quality, recommended)")
    channel = input("Channel [102]: ").strip() or "102"
    
    rtsp_url = f"rtsp://{username}:{password}@{camera_ip}:{port}/Streaming/Channels/{channel}"
    print(f"\n🔗 Generated RTSP URL:")
    print(f"rtsp://{username}:********@{camera_ip}:{port}/Streaming/Channels/{channel}")
    
    return rtsp_url

def test_hikvision_api():
    print("\n" + "=" * 70)
    print("🔌 TESTING HIKVISION API (ISAPI)")
    print("=" * 70)
    
    username = os.getenv("HIKVISION_USERNAME", input("Username: "))
    password = os.getenv("HIKVISION_PASSWORD", input("Password: "))
    camera_ip = input("Camera IP: ")
    
    from src.camera_handler import HikVisionAPI
    
    api = HikVisionAPI(camera_ip, username, password)
    
    print("\n1. Testing device info...")
    result = api.get_device_info()
    if result['success']:
        print(" ✅ Device Info Retrieved")
    else:
        print(f" ❌ Failed: {result['error']}")
        
    print("\n2. Testing stream channels...")
    result = api.get_stream_channels()
    if result['success']:
        print(" ✅ Stream Channels Retrieved")
    else:
        print(f" ❌ Failed: {result['error']}")
        
def main():
    print("\n" + "=" * 70)
    print("🎥 CCTV ANALYZER - CAMERA CONNECTION TESTER")
    print("=" * 70)
    
    print("\nOptions:")
    print("1. Test with custom RTSP URL")
    print("2. Build RTSP URL and test")
    print("3. Test HIKVision API (ISAPI)")
    print("4. Quick test with .env settings")
    
    choice = input("\nSelect an option [1-4]: ").strip()
    
    if choice == '1':
        rtsp_url = input("\nEnter full RTSP URL: ").strip()
        duration = int(input("Test duration in seconds [10]: ").strip() or "10")
        test_rtsp_connection(rtsp_url, duration)
    
    elif choice == "2":
        rtsp_url = build_rtsp_url()
        duration = int(input("\nTest duration in seconds [10]: ").strip() or "10")
        test_rtsp_connection(rtsp_url, duration)
    
    elif choice == "3":
        test_hikvision_api()
    
    elif choice == "4":
        username = os.getenv("HIKVISION_USERNAME", "admin")
        password = os.getenv("HIKVISION_PASSWORD")
        camera_ip = os.getenv("CAMERA_1_IP", "192.168.1.64")
        
        if not password:
            print("\n❌ ERROR: HIKVISION_PASSWORD not set in .env file")
            return
        
        rtsp_url = f"rtsp://{username}:{password}@{camera_ip}:554/Streaming/Channels/102"
        print(f"\nUsing settings from .env file")
        print(f"Camera IP: {camera_ip}")
        test_rtsp_connection(rtsp_url, 10)
    
    else:
        print("\n❌ Invalid option")
        
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n❌ Test interrupted by user.")
        sys.exit(0)