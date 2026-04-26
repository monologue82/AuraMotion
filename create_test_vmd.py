import struct
import numpy as np
from typing import List, Dict
import os


class MockLandmark:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


class SimpleVMDExporter:
    """简化的VMD导出器，确保文件格式完全正确"""
    
    def __init__(self):
        self.bone_names = [
            "全ての親", "センター", "グルーブ", "腰", "上半身", "上半身2", "首", "頭",
            "左肩", "左腕", "左ひじ", "左手首", "左足", "左ひざ", "左足首",
            "右肩", "右腕", "右ひじ", "右手首", "右足", "右ひざ", "右足首"
        ]
        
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
    
    def export(self, frames_data: List[Dict], output_path: str):
        """导出VMD文件"""
        
        # 计算总帧数
        total_frames = len(frames_data)
        
        # 每个骨骼帧的大小：15(名称) + 4(帧号) + 12(位置) + 16(旋转) + 64(插值) = 111 bytes
        bone_frame_size = 111
        
        # 骨骼帧总数
        bone_frame_count = total_frames * len(self.mp_to_mmd)
        
        # 骨骼数据总大小
        bone_data_size = 4 + (bone_frame_count * bone_frame_size)
        
        # 其他数据（变形、相机等）：每个4字节（数量）
        other_count = 5  # morph, camera, light, shadow, ik
        
        # 总文件大小：30(header) + 20(model_name) + bone_data + 20(other)
        total_size = 30 + 20 + bone_data_size + (other_count * 4)
        
        print(f"Calculated VMD size: {total_size} bytes")
        print(f"  Header: 30")
        print(f"  Model name: 20")
        print(f"  Bone data: 4 + ({total_frames} x {len(self.mp_to_mmd)} x {bone_frame_size}) = {bone_data_size}")
        print(f"  Other sections: {other_count} x 4 = {other_count * 4}")
        
        # 创建字节数组
        buffer = bytearray(total_size)
        offset = 0
        
        # 写入文件头 - 确保是30字节
        header = b'Vocaloid Motion Data 0002\x00'.ljust(30, b'\x00')
        buffer[offset:offset+30] = header
        offset += 30
        
        # 写入模型名称（20 bytes）
        model_name = b'AuraMotion'.ljust(20, b'\x00')
        buffer[offset:offset+20] = model_name
        offset += 20
        
        print(f"After header and model name: offset = {offset}")
        
        # 写入骨骼动画数据数量
        struct.pack_into('<I', buffer, offset, bone_frame_count)
        offset += 4
        
        # 写入骨骼动画数据
        for frame_idx, frame_data in enumerate(frames_data):
            if frame_data.get('pose'):
                landmarks = frame_data['pose']
                
                for mp_idx, mmd_bone in self.mp_to_mmd.items():
                    if mp_idx < len(landmarks):
                        lm = landmarks[mp_idx]
                        
                        # 骨骼名称（15 bytes）
                        bone_bytes = mmd_bone.encode('shift_jis').ljust(15, b'\x00')[:15]
                        buffer[offset:offset+15] = bone_bytes
                        offset += 15
                        
                        # 帧号（4 bytes）
                        struct.pack_into('<I', buffer, offset, frame_idx)
                        offset += 4
                        
                        # 位置（12 bytes）
                        pos = [lm.x * 10 - 5, lm.y * 10 - 5, lm.z * 10]
                        struct.pack_into('<fff', buffer, offset, pos[0], pos[1], pos[2])
                        offset += 12
                        
                        # 旋转（16 bytes）
                        rot = [0.0, 0.0, 0.0, 1.0]
                        struct.pack_into('<ffff', buffer, offset, rot[0], rot[1], rot[2], rot[3])
                        offset += 16
                        
                        # 插值数据（64 bytes）
                        buffer[offset:offset+64] = b'\x00' * 64
                        offset += 64
        
        print(f"After bone data: offset = {offset}")
        
        # 写入变形数据数量（0）
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        # 写入相机数据数量（0）
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        # 写入光照数据数量（0）
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        # 写入阴影数据数量（0）
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        # 写入IK数据数量（0）
        struct.pack_into('<I', buffer, offset, 0)
        offset += 4
        
        # 验证最终偏移量
        print(f"Final offset: {offset}, Buffer size: {len(buffer)}")
        
        if offset != total_size:
            print(f"WARNING: Offset mismatch! Expected {total_size}, got {offset}")
        
        # 写入文件
        with open(output_path, 'wb') as f:
            f.write(buffer)
        
        print(f"VMD file written: {output_path}")
        print(f"Actual file size: {os.path.getsize(output_path)} bytes")


def create_test_vmd():
    """创建测试VMD文件"""
    exporter = SimpleVMDExporter()
    
    # 创建测试数据 - 30帧
    test_frames = []
    for i in range(30):
        landmarks = []
        for j in range(30):
            x = 0.5 + (i / 100.0)
            y = 0.5 + (i / 100.0)
            z = 0.5 + (i / 100.0)
            landmarks.append(MockLandmark(x, y, z))
        
        test_frames.append({
            'pose': landmarks
        })
    
    output_path = 'static/animations/test_motion.vmd'
    exporter.export(test_frames, output_path)
    
    print(f"\nTest VMD file created: {output_path}")


if __name__ == "__main__":
    create_test_vmd()
