import cv2
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from config import Config

def test_opencv_direct():
    print("=" * 70)
    print("🔍 TEST 1: Direct OpenCV Connection")
    print("=" * 70)
    
    if not Config.CAMERAS:
        print("❌ No cameras configured in config.py")
        return False
    
    camera = Config.CAMERAS[0]
    print(f"\nTesting camera: {camera.name}")
    print(f"RTSP URL: {camera.rtsp_url[:50]}...\n")
    
    print("Attempting connection...")
    cap = cv2.VideoCapture(camera.rtsp_url)
    
    if not cap.isOpened():
        print("❌ Failed to open stream")
        print("\nPossible issues:")
        print("1. Camera is offline")
        print("2. Wrong IP address")
        print("3. Wrong credentials")
        print("4. RTSP not enabled on camera")
        return False
    
    print("✅ Stream opened successfully")
    
    print("\nTrying to read frames...")
    success_count = 0
    fail_count = 0
    
    for i in range(10):
        ret, frame = cap.read()
        if ret and frame is not None:
            success_count += 1
            print(f"   Frame {i+1}: ✅ Success ({frame.shape})")
        else:
            fail_count += 1
            print(f"   Frame {i+1}: ❌ Failed (ret={ret})")
        time.sleep(0.1)
    
    cap.release()
    
    print(f"\nResults: {success_count}/10 frames received")
    
    if success_count == 0:
        print("\n❌ No frames received!")
        print("\nPossible issues:")
        print("1. Camera is streaming but no data")
        print("2. Network issues")
        print("3. Wrong stream channel")
        print("\nTry:")
        print(f"   python test_camera.py")
        return False
    elif success_count < 10:
        print(f"\n⚠️  Only {success_count} frames received")
        print("Connection is unstable")
        return False
    else:
        print("\n✅ All frames received successfully!")
        return True


def test_with_camera_handler():
    print("\n" + "=" * 70)
    print("🔍 TEST 2: Using CameraStream Class")
    print("=" * 70)
    
    from camera_handler import CameraStream
    
    camera = Config.CAMERAS[0]
    print(f"\nCreating CameraStream for: {camera.name}")
    
    stream = CameraStream(camera)
    
    print("Connecting...")
    if not stream.connect():
        print("❌ Connection failed")
        return False
    
    print("✅ Connected")
    
    print("Starting stream...")
    stream.start()
    
    print("Waiting for frames...")
    time.sleep(3)  # Give it time to fill the queue
    
    print(f"\nFrame queue size: {stream.frame_queue.qsize()}")
    print(f"Frames captured: {stream.frame_count}")
    
    if stream.frame_count == 0:
        print("\n❌ No frames captured by background thread!")
        print("\nChecking thread status:")
        print(f"   Thread alive: {stream.thread.is_alive() if stream.thread else 'No thread'}")
        print(f"   Running flag: {stream.running}")
        print(f"   Cap opened: {stream.cap.isOpened() if stream.cap else 'No cap'}")
        stream.stop()
        return False
    
    print("\nTrying to get frames from queue...")
    received_frames = 0
    for i in range(5):
        frame_data = stream.get_frame()
        if frame_data:
            received_frames += 1
            print(f"   Frame {i+1}: ✅ Got frame {frame_data['frame_number']}")
        else:
            print(f"   Frame {i+1}: ⚠️  Queue empty")
        time.sleep(0.2)
    
    stream.stop()
    
    if received_frames > 0:
        print(f"\n✅ Successfully received {received_frames} frames from queue")
        return True
    else:
        print("\n❌ Could not get frames from queue")
        return False


def test_display():
    print("\n" + "=" * 70)
    print("🔍 TEST 3: Video Display Test")
    print("=" * 70)
    
    camera = Config.CAMERAS[0]
    print(f"\nOpening video window for: {camera.name}")
    print("Press 'q' to close the window\n")
    
    cap = cv2.VideoCapture(camera.rtsp_url)
    
    if not cap.isOpened():
        print("❌ Cannot open stream")
        return False
    
    print("✅ Displaying video... (press 'q' to quit)")
    
    frame_count = 0
    start_time = time.time()
    
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print(f"\n⚠️  Frame read failed at count: {frame_count}")
            break
        
        frame_count += 1
        
        frame = cv2.resize(frame, (640, 480))
        
        cv2.putText(frame, f"Frame: {frame_count}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        elapsed = time.time() - start_time
        fps = frame_count / elapsed if elapsed > 0 else 0
        cv2.putText(frame, f"FPS: {fps:.1f}", (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        cv2.imshow("Camera Test", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print(f"\n✅ Displayed {frame_count} frames")
            break
        
        # Auto-stop after 100 frames
        if frame_count >= 100:
            print(f"\n✅ Successfully displayed {frame_count} frames")
            break
    
    cap.release()
    cv2.destroyAllWindows()
    
    return frame_count > 0


def main():
    print("\n" + "=" * 70)
    print("🔬 CAMERA DIAGNOSTIC TOOL")
    print("=" * 70)
    print()
    
    tests = [
        ("Direct OpenCV Connection", test_opencv_direct),
        ("CameraStream Class", test_with_camera_handler),
        ("Video Display", test_display),
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n❌ Test crashed: {e}")
            import traceback
            traceback.print_exc()
            results[name] = False
        
        input("\nPress Enter to continue to next test...")
    
    print("\n" + "=" * 70)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 70)
    
    for name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{name:30s} - {status}")
    
    print()
    
    if all(results.values()):
        print("✅ All tests passed! Camera is working correctly.")
        print("\nThe issue might be in the main application logic.")
        print("Try running: python main.py")
    else:
        print("⚠️  Some tests failed. See details above.")
        print("\nRecommendations:")
        if not results.get("Direct OpenCV Connection"):
            print("   1. Check camera connection with: python test_camera.py")
            print("   2. Verify RTSP URL is correct")
            print("   3. Try different stream channel (101 vs 102)")
        if not results.get("CameraStream Class"):
            print("   1. Check for errors in camera_handler.py")
            print("   2. Verify threading is working")
        if not results.get("Video Display"):
            print("   1. Check if OpenCV display is working")
            print("   2. Try running from GUI terminal, not SSH")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Diagnostic interrupted")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()