#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 测试VMD导出

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from vmd_exporter import VMDExporter


class MockLandmark:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


def test_vmd_export():
    """测试VMD导出"""
    print("Testing VMD export with correct format...")

    # 创建测试数据 - 30帧
    test_frames = []
    for i in range(30):
        landmarks = []
        for j in range(33):  # 33个MediaPipe关键点
            x = 0.5 + (i / 100.0)
            y = 0.5 + (i / 100.0)
            z = 0.5 + (i / 100.0)
            landmarks.append(MockLandmark(x, y, z))

        test_frames.append({
            'pose': landmarks
        })

    # 导出VMD文件
    exporter = VMDExporter()
    output_path = 'static/animations/test_motion.vmd'

    print(f"[Test] Exporting {len(test_frames)} frames...")
    exporter.export_motion_vmd(test_frames, output_path)

    # 验证文件
    if os.path.exists(output_path):
        file_size = os.path.getsize(output_path)
        print(f"[Test] VMD file created: {output_path}")
        print(f"[Test] File size: {file_size} bytes")

        # 计算预期大小
        # Header: 30 bytes
        # Model name: 20 bytes
        # Bone count: 4 bytes
        # Bone frames: 30 frames * 11 bones * 111 bytes = 36630 bytes
        # Other counts: 5 * 4 bytes = 20 bytes
        expected_size = 30 + 20 + 4 + (30 * 11 * 111) + 20
        print(f"[Test] Expected size: {expected_size} bytes")

        if file_size == expected_size:
            print("[Test] SUCCESS: File size matches!")
        else:
            print(f"[Test] WARNING: File size mismatch! Diff: {file_size - expected_size} bytes")

        # 检查文件头
        with open(output_path, 'rb') as f:
            header = f.read(30)
            print(f"[Test] Header: {header[:20]}...")
    else:
        print("[Test] ERROR: VMD file not created!")


if __name__ == "__main__":
    test_vmd_export()
