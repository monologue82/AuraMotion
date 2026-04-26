#!/usr/bin/env python
# -*- coding: utf-8 -*-
# VMD Export Module - Based on OpenMMD project
# Reference: https://github.com/peterljq/OpenMMD

import struct
import numpy as np
from typing import List, Dict, Tuple
import os


class VMDExporter:
    """VMD文件导出器 - 基于OpenMMD的正确实现"""

    # MMD骨骼名称（按正确顺序）
    BONE_NAMES = [
        '上半身',      # 0: Upper body
        '下半身',      # 1: Lower body
        '頭',         # 2: Head
        '左腕',        # 3: Left arm
        '左ひじ',      # 4: Left elbow
        '右腕',        # 5: Right arm
        '右ひじ',      # 6: Right elbow
        '左足',        # 7: Left leg
        '左ひざ',      # 8: Left knee
        '右足',        # 9: Right leg
        '右ひざ',      # 10: Right knee
    ]

    # MediaPipe到MMD骨骼的映射（索引对应）
    MP_TO_MMD = {
        # OpenPose/COCO 18点格式 -> MMD骨骼
        0: 2,   # Nose -> 頭
        1: 2,   # Neck -> 頭
        2: 9,   # Right Shoulder -> 右足 (simplified)
        3: 9,   # Right Elbow -> 右足
        4: 9,   # Right Wrist -> 右足
        5: 7,   # Left Shoulder -> 左足
        6: 7,   # Left Elbow -> 左足
        7: 7,   # Left Wrist -> 左足
        8: 1,   # Right Hip -> 下半身
        9: 1,   # Right Knee -> 下半身
        10: 1,  # Right Ankle -> 下半身
        11: 1,  # Left Hip -> 下半身
        12: 1,  # Left Knee -> 下半身
        13: 1,  # Left Ankle -> 下半身
        14: 0,  # Background -> 上半身
        15: 0,  # Background
        16: 0,  # Background
        17: 0,  # Background
    }

    def __init__(self):
        self.bone_names = self.BONE_NAMES

    def export_pose_vmd(self, landmarks: Dict, output_path: str):
        """导出单帧姿势为VMD文件"""
        with open(output_path, 'wb') as f:
            # 文件头 (30字节)
            f.write(b'Vocaloid Motion Data 0002\x00\x00\x00\x00\x00')

            # 模型名称 (20字节)
            f.write(b'Dummy Model Name    ')

            # 骨骼帧数量
            bone_count = len(self.bone_names)
            f.write(struct.pack('<I', bone_count))

            # 写入每个骨骼帧
            for i, bone_name in enumerate(self.bone_names):
                # 骨骼名称 (15字节，使用Shift-JIS编码)
                bone_bytes = bone_name.encode('shift_jis').ljust(15, b'\x00')[:15]
                f.write(bone_bytes)

                # 帧号 (4字节)
                f.write(struct.pack('<I', 0))

                # 位置 (12字节) - 所有骨骼位置设为0
                f.write(struct.pack('<fff', 0.0, 0.0, 0.0))

                # 旋转 (16字节) - 单位四元数
                f.write(struct.pack('<ffff', 0.0, 0.0, 0.0, 1.0))

                # 插值数据 (64字节)
                f.write(b'\x00' * 64)

            # 表情帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 相机帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 照明帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 阴影帧数量 (0)
            f.write(struct.pack('<I', 0))

            # IK帧数量 (0)
            f.write(struct.pack('<I', 0))

    def export_motion_vmd(self, frames_data: List[Dict], output_path: str, fps: float = 30.0):
        """导出多帧动作为VMD文件"""
        if not frames_data:
            print("[VMD] No frames to export")
            return

        # 计算骨骼帧总数
        total_frames = len(frames_data)
        bone_count_per_frame = len(self.bone_names)
        total_bone_frames = total_frames * bone_count_per_frame

        print(f"[VMD] Exporting {total_frames} frames, {total_bone_frames} bone keyframes")

        # 计算VMD文件大小
        # 30 (header) + 20 (model name) + 4 (bone count) + N*111 (bone frames) + 5*4 (other counts)
        estimated_size = 30 + 20 + 4 + (total_bone_frames * 111) + 20

        with open(output_path, 'wb') as f:
            # 文件头 (30字节)
            header = b'Vocaloid Motion Data 0002\x00\x00\x00\x00\x00'
            f.write(header)

            # 模型名称 (20字节)
            model_name = b'AuraMotionVMDExport'[:20].ljust(20, b'\x00')
            f.write(model_name)

            # 骨骼帧数量
            f.write(struct.pack('<I', total_bone_frames))

            # 写入骨骼帧数据
            for frame_idx, frame_data in enumerate(frames_data):
                landmarks = frame_data.get('pose', [])

                # 为每个骨骼生成帧数据
                for bone_idx, bone_name in enumerate(self.bone_names):
                    # 骨骼名称 (15字节)
                    bone_bytes = bone_name.encode('shift_jis').ljust(15, b'\x00')[:15]
                    f.write(bone_bytes)

                    # 帧号 (4字节)
                    f.write(struct.pack('<I', frame_idx))

                    # 位置 (12字节)
                    # 从landmarks中提取对应骨骼的位置
                    pos = self._get_bone_position(bone_idx, landmarks, frame_idx, total_frames)
                    f.write(struct.pack('<fff', pos[0], pos[1], pos[2]))

                    # 旋转 (16字节) - 计算骨骼旋转
                    rot = self._calculate_bone_rotation(bone_idx, landmarks, frame_idx, frames_data)
                    f.write(struct.pack('<ffff', rot[0], rot[1], rot[2], rot[3]))

                    # 插值数据 (64字节) - 使用默认值
                    f.write(b'\x00' * 64)

                # 每100帧输出一次进度
                if (frame_idx + 1) % 100 == 0:
                    print(f"[VMD] Progress: {frame_idx + 1}/{total_frames} frames")

            # 表情帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 相机帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 照明帧数量 (0)
            f.write(struct.pack('<I', 0))

            # 阴影帧数量 (0)
            f.write(struct.pack('<I', 0))

            # IK帧数量 (0)
            f.write(struct.pack('<I', 0))

        # 验证文件
        actual_size = os.path.getsize(output_path)
        print(f"[VMD] Export complete: {output_path}")
        print(f"[VMD] File size: {actual_size} bytes (estimated: {estimated_size})")

    def _get_bone_position(self, bone_idx: int, landmarks, frame_idx: int, total_frames: int) -> Tuple[float, float, float]:
        """获取骨骼位置"""
        # 默认位置
        default_pos = [0.0, 0.0, 0.0]

        if not landmarks or len(landmarks) == 0:
            return default_pos

        try:
            # 根据骨骼索引找到对应的MediaPipe关键点
            mp_indices = self._get_mp_indices_for_bone(bone_idx)

            if not mp_indices:
                return default_pos

            # 计算平均位置
            x, y, z = 0.0, 0.0, 0.0
            count = 0

            for mp_idx in mp_indices:
                if mp_idx < len(landmarks):
                    lm = landmarks[mp_idx]
                    x += lm.x
                    y += lm.y
                    z += lm.z
                    count += 1

            if count > 0:
                x /= count
                y /= count
                z /= count

                # 坐标转换 (MediaPipe -> MMD)
                # MediaPipe: x向右, y向上, z朝前
                # MMD: x向右, y向上, z朝前
                return (x * 10 - 5, y * 10 - 5, z * 10)

        except Exception as e:
            print(f"[VMD] Error getting bone position for bone {bone_idx}: {e}")

        return default_pos

    def _get_mp_indices_for_bone(self, bone_idx: int) -> List[int]:
        """获取对应骨骼的MediaPipe关键点索引"""
        # MediaPipe Pose landmark indices (33 points)
        # Simplified mapping for basic bones
        mapping = {
            0: [],  # 上半身 - 需要特殊计算
            1: [],  # 下半身 - 需要特殊计算
            2: [0, 1],  # 頭 - nose, eyes
            3: [11, 12],  # 左腕 - shoulders
            4: [11],  # 左ひじ - left shoulder
            5: [12, 13],  # 右腕 - shoulders
            6: [12],  # 右ひじ - right shoulder
            7: [23, 24],  # 左足 - hips
            8: [25],  # 左ひざ - left hip
            9: [24, 25],  # 右足 - hips
            10: [26],  # 右ひざ - right hip
        }
        return mapping.get(bone_idx, [])

    def _calculate_bone_rotation(self, bone_idx: int, landmarks, frame_idx: int, all_frames: List[Dict]) -> Tuple[float, float, float, float]:
        """计算骨骼旋转四元数"""
        # 默认返回单位四元数
        return (0.0, 0.0, 0.0, 1.0)
