#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 检查VMD文件格式

import struct

# 打开测试生成的VMD文件
with open('E:\\AuraMotion\\static\\animations\\test_motion.vmd', 'rb') as f:
    data = f.read()

print(f"Total file size: {len(data)} bytes")
print(f"Header (30 bytes): {data[0:30]}")
print(f"Model name (20 bytes): {data[30:50]}")
print(f"Bone count offset: 50-53")

# 解析骨骼数量
bone_count = struct.unpack('<I', data[50:54])[0]
print(f"Bone count: {bone_count}")

# 计算理论大小
# 30 (header) + 20 (model name) + 4 (bone count) + N*111 (bone frames) + 20 (other counts)
expected_without_bones = 30 + 20 + 4 + 20
bones_size = bone_count * 111
expected_total = expected_without_bones + bones_size

print(f"\nExpected breakdown:")
print(f"  Header: 30")
print(f"  Model name: 20")
print(f"  Bone count: 4")
print(f"  Bone frames: {bone_count} * 111 = {bones_size}")
print(f"  Other counts: 20")
print(f"  Total expected: {expected_total}")
print(f"  Actual: {len(data)}")
print(f"  Diff: {len(data) - expected_total}")
