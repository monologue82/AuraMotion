import requests
import time
import os

BASE_URL = "http://127.0.0.1:5002"
VIDEO_PATH = "E:\\AuraMotion\\test_video.mp4"

def test_video_processing():
    print("[TEST] Starting video processing test...")

    # 检查视频文件
    if not os.path.exists(VIDEO_PATH):
        print(f"[ERROR] Video file not found: {VIDEO_PATH}")
        return

    file_size = os.path.getsize(VIDEO_PATH)
    print(f"[INFO] Video file size: {file_size / (1024*1024):.2f} MB")

    # 1. 上传文件
    print("[STEP 1] Uploading video file...")
    try:
        with open(VIDEO_PATH, 'rb') as f:
            files = {'file': ('test_video.mp4', f, 'video/mp4')}
            data = {
                'mode': 'full',
                'model_type': 'preset',
                'model_name': '塞尔凯特'
            }
            response = requests.post(f"{BASE_URL}/api/upload", files=files, data=data, timeout=300)
            response.raise_for_status()
            upload_result = response.json()
            task_id = upload_result.get('task_id')
            print(f"[SUCCESS] Upload complete. Task ID: {task_id}")
    except Exception as e:
        print(f"[ERROR] Upload failed: {e}")
        return

    # 2. 开始处理
    print("[STEP 2] Starting video processing...")
    try:
        process_response = requests.post(
            f"{BASE_URL}/api/process",
            json={
                'task_id': task_id,
                'mode': 'full',
                'model_type': 'preset',
                'model_name': '塞尔凯特'
            },
            timeout=10
        )
        process_response.raise_for_status()
        print("[SUCCESS] Processing started")
    except Exception as e:
        print(f"[ERROR] Failed to start processing: {e}")
        return

    # 3. 轮询处理状态
    print("[STEP 3] Monitoring processing progress...")
    try:
        while True:
            status_response = requests.get(f"{BASE_URL}/api/status/{task_id}", timeout=10)
            status_response.raise_for_status()
            status = status_response.json()

            progress = status.get('progress', 0)
            task_status = status.get('status', 'unknown')

            print(f"[PROGRESS] Status: {task_status}, Progress: {progress}%")

            if task_status == 'completed':
                print("[SUCCESS] Processing completed!")
                print(f"[RESULT] Preview video: {status.get('preview_video')}")
                print(f"[RESULT] VMD file: {status.get('vmd_file')}")
                print(f"[RESULT] Video info: {status.get('video_info')}")
                break
            elif task_status == 'error':
                print(f"[ERROR] Processing failed: {status.get('error')}")
                break

            time.sleep(2)

    except Exception as e:
        print(f"[ERROR] Status check failed: {e}")
        return

    print("[TEST] Test completed!")

if __name__ == "__main__":
    test_video_processing()
