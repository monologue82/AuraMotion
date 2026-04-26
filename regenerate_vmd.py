import sys
import os
import cv2
import numpy as np

# 添加src目录到路径
src_path = os.path.join(os.path.dirname(__file__), 'src')
if src_path not in sys.path:
    sys.path.insert(0, src_path)

from pose_detector import PoseDetector
from vmd_exporter import VMDExporter


class MockLandmark:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


class SimpleVMDExporter:
    """简化的VMD导出器"""
    
    def __init__(self):
        self.mp_to_mmd = {
            11: "左肩", 12: "右肩",
            13: "左腕", 14: "右腕",
            15: "左ひじ", 16: "右ひじ",
            17: "左手首", 18: "右手首",
            23: "左足", 24: "右足",
            25: "左ひざ", 26: "右ひざ",
            27: "左足首", 28: "右足首",
            0: "頭",
            1: "首",
            24: "センター"
        }
    
    def export(self, frames_data, output_path):
        total_frames = len(frames_data)
        bone_frame_size = 111
        bone_frame_count = total_frames * len(self.mp_to_mmd)
        bone_data_size = 4 + (bone_frame_count * bone_frame_size)
        other_count = 5
        
        total_size = 30 + 20 + bone_data_size + (other_count * 4)
        
        buffer = bytearray(total_size)
        offset = 0
        
        header = b'Vocaloid Motion Data 0002\x00'.ljust(30, b'\x00')
        buffer[offset:offset+30] = header
        offset += 30
        
        model_name = b'AuraMotion'.ljust(20, b'\x00')
        buffer[offset:offset+20] = model_name
        offset += 20
        
        import struct
        struct.pack_into('<I', buffer, offset, bone_frame_count)
        offset += 4
        
        for frame_idx, frame_data in enumerate(frames_data):
            if frame_data.get('pose'):
                landmarks = frame_data['pose']
                
                for mp_idx, mmd_bone in self.mp_to_mmd.items():
                    if mp_idx < len(landmarks):
                        lm = landmarks[mp_idx]
                        
                        bone_bytes = mmd_bone.encode('shift_jis').ljust(15, b'\x00')[:15]
                        buffer[offset:offset+15] = bone_bytes
                        offset += 15
                        
                        struct.pack_into('<I', buffer, offset, frame_idx)
                        offset += 4
                        
                        pos = [lm.x * 10 - 5, lm.y * 10 - 5, lm.z * 10]
                        struct.pack_into('<fff', buffer, offset, pos[0], pos[1], pos[2])
                        offset += 12
                        
                        rot = [0.0, 0.0, 0.0, 1.0]
                        struct.pack_into('<ffff', buffer, offset, rot[0], rot[1], rot[2], rot[3])
                        offset += 16
                        
                        buffer[offset:offset+64] = b'\x00' * 64
                        offset += 64
        
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        with open(output_path, 'wb') as f:
            f.write(buffer)
        
        print(f"VMD exported: {output_path}, size: {os.path.getsize(output_path)} bytes")


def regenerate_vmd():
    frames_dir = 'E:\\AuraMotion\\static\\processed\\2329e41f-f7fd-4f8b-bdfd-89361b2d090f'
    output_path = 'E:\\AuraMotion\\static\\animations\\test_motion.vmd'
    
    detector = PoseDetector(mode='full')
    exporter = SimpleVMDExporter()
    
    frame_files = sorted([f for f in os.listdir(frames_dir) if f.startswith('frame_') and f.endswith('.jpg')])
    
    print(f"Found {len(frame_files)} frames")
    
    results = []
    for i, frame_file in enumerate(frame_files):
        frame_path = os.path.join(frames_dir, frame_file)
        frame = cv2.imread(frame_path)
        
        if frame is None:
            print(f"Failed to load frame: {frame_file}")
            continue
        
        annotated_frame, result_data = detector.process_image(frame)
        results.append(result_data)
        
        if (i + 1) % 50 == 0:
            print(f"Processed {i + 1}/{len(frame_files)} frames")
        
        if i >= 299:  # 限制处理前300帧
            break
    
    print(f"Total processed: {len(results)} frames")
    
    if len(results) > 0:
        exporter.export(results, output_path)
        print(f"SUCCESS: VMD file generated: {output_path}")
    else:
        print("ERROR: No frames processed")


if __name__ == "__main__":
    regenerate_vmd()
