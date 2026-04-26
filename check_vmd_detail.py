#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 详细检查VMD文件格式

import struct

# 打开测试生成的VMD文件
with open('E:\\AuraMotion\\static\\animations\\test_motion.vmd', 'rb') as f:
    data = f.read()

print(f"Total file size: {len(data)} bytes\n")

# 检查头部
header = data[0:30]
print(f"Header (30 bytes): {header}")
print(f"Header hex: {header.hex()}")

# 检查模型名称
model_name = data[30:50]
print(f"\nModel name (20 bytes): {model_name}")
print(f"Model name hex: {model_name.hex()}")

# 检查骨骼数量（使用<L格式）
bone_count_l = struct.unpack('<L', data[50:54])[0]
bone_count_i = struct.unpack('<I', data[50:54])[0]
print(f"\nBone count:")
print(f"  <L format: {bone_count_l}")
print(f"  <I format: {bone_count_i}")

# 计算理论值
# 30帧 * 11骨骼 = 330
expected_bones = 30 * 11
print(f"  Expected: {expected_bones}")

# 如果骨骼计数不对，显示接下来的字节
if bone_count_l != expected_bones:
    print(f"\n  Next 20 bytes after bone count:")
    print(f"  {data[54:74].hex()}")

# 计算每个骨骼帧的大小
bone_frame_size = 15 + 4 + 12 + 16 + 64  # 111 bytes
print(f"\nBone frame structure:")
print(f"  Name: 15 bytes")
print(f"  Frame: 4 bytes")
print(f"  Position: 12 bytes")
print(f"  Rotation: 16 bytes")
print(f"  Interpolation: 64 bytes")
print(f"  Total: {bone_frame_size} bytes")

# 检查第一个骨骼帧
if len(data) > 74:
    first_bone = data[54:165]  # 第一个骨骼帧应该是111字节
    print(f"\nFirst bone frame (111 bytes):")
    print(f"  Name (15): {first_bone[0:15]}")
    print(f"  Frame (4): {struct.unpack('<I', first_bone[15:19])[0]}")
    print(f"  Position (12): {struct.unpack('<fff', first_bone[19:31])}")
    print(f"  Rotation (16): {struct.unpack('<ffff', first_bone[31:47])}")
