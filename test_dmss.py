import cv2
import time

def test_dmss_rtsp_formats(ip: str, username: str, password: str, port: int = 554):
    print("=" * 70)
    print("🔍 DMSS/DAHUA CAMERA RTSP TESTER")
    print("=" * 70)
    print(f"\nCamera IP: {ip}")
    print(f"Username: {username}")
    print(f"Port: {port}")
    
    url_formats = [
        f"rtsp://{username}:{password}@{ip}:{port}/cam/realmonitor?channel=1&subtype=0",
        
        f"rtsp://{username}:{password}@{ip}:{port}/cam/realmonitor?channel=1&subtype=1",
        
        f"rtsp://{username}:{password}@{ip}:{port}/live/ch00_0",
        f"rtsp://{username}:{password}@{ip}:{port}/live/ch00_1",
        
        f"rtsp://{username}:{password}@{ip}:{port}/11",
        f"rtsp://{username}:{password}@{ip}:{port}/12",
        
        f"rtsp://{username}:{password}@{ip}:{port}/",
        f"rtsp://{username}:{password}@{ip}:{port}/h264",
        
        f"rtsp://{username}:{password}@{ip}:{port}/onvif1",
        f"rtsp://{username}:{password}@{ip}:{port}/Streaming/Channels/101",
    ]
    
    working_urls = []
    
    print(f"\n🔄 Testing {len(url_formats)} URL formats...\n")
    
    for i, url in enumerate(url_formats, 1):
        # Show URL (hide password)
        display_url = url.replace(password, "********")
        print(f"[{i}/{len(url_formats)}] Testing: {display_url}")
        
        cap = cv2.VideoCapture(url)
        
        if not cap.isOpened():
            print("     ❌ Failed to connect")
            cap.release()
            continue
        
        ret, frame = cap.read()
        
        if not ret or frame is None:
            print("     ⚠️  Connected but cannot read frame")
            cap.release()
            continue
        
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        print(f"     ✅ SUCCESS! Resolution: {width}x{height}, FPS: {fps}")
        working_urls.append({
            'url': url,
            'width': width,
            'height': height,
            'fps': fps
        })
        
        print("     📺 Showing preview (press 'q' to continue to next format)...")
        
        start_time = time.time()
        while (time.time() - start_time) < 3:  # Show for 3 seconds
            ret, frame = cap.read()
            if ret:
                cv2.imshow(f"Preview - Format {i}", frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        
        cv2.destroyAllWindows()
        cap.release()
        print()
    
    print("=" * 70)
    print("📊 TEST RESULTS")
    print("=" * 70)
    
    if working_urls:
        print(f"\n✅ Found {len(working_urls)} working URL format(s):\n")
        for i, url_info in enumerate(working_urls, 1):
            display_url = url_info['url'].replace(password, "********")
            print(f"{i}. {display_url}")
            print(f"   Resolution: {url_info['width']}x{url_info['height']}")
            print(f"   FPS: {url_info['fps']}")
            print()
        
        print("💡 RECOMMENDED: Use the sub-stream (lower resolution) for better performance")
        print("\n📋 Add this to your config.py:")
        print("\n```python")
        best_url = working_urls[0]['url']
        print(f'rtsp_url="{best_url.replace(password, "{CAMERA_PASSWORD}")}"')
        print("```\n")
    else:
        print("\n❌ No working URL formats found")
        print("\nTroubleshooting:")
        print("1. Verify the camera IP address is correct")
        print("2. Check username and password")
        print("3. Ensure RTSP is enabled in camera settings")
        print("4. Try accessing camera through DMSS app first")
        print("5. Check if camera is on same network")
        print("6. Try port 8554 instead of 554")
        print("7. Check camera manufacturer documentation")
    
    return working_urls


def find_dmss_camera_info():
    print("=" * 70)
    print("🔧 DMSS CAMERA INFO FINDER")
    print("=" * 70)
    print("\nHow to find your camera info through DMSS app:")
    print("\n1. Open DMSS app on your phone")
    print("2. Long-press on the camera you want to use")
    print("3. Select 'Device Settings' or 'Edit'")
    print("4. Look for 'Device Info' or 'Network Settings'")
    print("5. Note down:")
    print("   - IP Address (e.g., 192.168.1.100)")
    print("   - Port (usually 554 or 37777)")
    print("   - Username (usually 'admin')")
    print("   - Password")
    print("\nAlternatively:")
    print("- Use 'Config Tool' or 'Device Manager' PC software")
    print("- Check your router's DHCP client list")
    print("- Use IP scanner app like 'Fing'")
    
    print("\n" + "=" * 70)
    input("\nPress Enter when you have this information...")
    
    ip = input("\nEnter camera IP address: ").strip()
    username = input("Enter username [admin]: ").strip() or "admin"
    password = input("Enter password: ").strip()
    port = input("Enter port [554]: ").strip() or "554"
    
    return ip, username, password, int(port)


def check_camera_ports(ip: str):
    import socket
    
    print(f"\n🔍 Checking open ports on {ip}...")
    
    common_ports = {
        554: "RTSP",
        8554: "Alternative RTSP",
        37777: "TCP (Dahua)",
        80: "HTTP (Web interface)",
        443: "HTTPS",
        8000: "Alternative HTTP",
    }
    
    open_ports = []
    
    for port, service in common_ports.items():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((ip, port))
        sock.close()
        
        if result == 0:
            print(f"   ✅ Port {port} ({service}) - OPEN")
            open_ports.append(port)
        else:
            print(f"   ❌ Port {port} ({service}) - CLOSED")
    
    if 554 not in open_ports and 8554 not in open_ports:
        print("\n⚠️  WARNING: No RTSP ports open!")
        print("   RTSP might be disabled in camera settings")
    
    return open_ports


def main():
    print("\n🎥 DMSS CAMERA CONNECTION TESTER")
    print("\nOptions:")
    print("1. Test RTSP connection (I have camera info)")
    print("2. Help me find camera info")
    print("3. Check camera ports")
    
    choice = input("\nSelect option [1-3]: ").strip()
    
    if choice == "1":
        ip, username, password, port = find_dmss_camera_info()
        test_dmss_rtsp_formats(ip, username, password, port)
    
    elif choice == "2":
        find_dmss_camera_info()
        
        print("\n📝 Next steps:")
        print("1. Run this script again")
        print("2. Choose option 1")
        print("3. Enter the information you just noted")
    
    elif choice == "3":
        ip = input("\nEnter camera IP address: ").strip()
        check_camera_ports(ip)
        
        print("\n💡 If RTSP ports are open, run option 1 to test connection")
    
    else:
        print("Invalid option")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")