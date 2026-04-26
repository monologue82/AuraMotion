import sys
import os
from src.vmd_exporter import VMDExporter

# 添加src目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

class MockLandmark:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

def test_vmd_export():
    print("Testing VMD export...")
    
    # 创建测试数据
    test_frames = []
    for i in range(60):  # 2秒动画 @ 30fps
        # 模拟MediaPipe姿势数据
        landmarks = []
        for j in range(30):  # 30个关键点
            # 生成一些测试数据，让模型有动作
            x = 0.5 + (i / 100.0) * (1 if j % 2 == 0 else -1)
            y = 0.5 + (i / 100.0)
            z = 0.5 + (i / 100.0)
            landmarks.append(MockLandmark(x, y, z))
        
        test_frames.append({
            'pose': landmarks
        })
    
    # 导出VMD文件
    exporter = VMDExporter()
    output_path = 'static/animations/test_motion.vmd'
    
    try:
        exporter.export_motion_vmd(test_frames, output_path)
        print(f"OK VMD export successful: {output_path}")
        print(f"  File size: {os.path.getsize(output_path)} bytes")
        
        # 验证文件存在且有内容
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            print("OK VMD file generated successfully")
        else:
            print("ERROR VMD file not generated or empty")
            
    except Exception as e:
        print(f"ERROR VMD export failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_vmd_export()
