# AuraMotion 快速开始指南

## 🚀 启动项目

### Windows
直接双击 `start.bat` 启动

### 或手动启动
```bash
# 1. 激活虚拟环境
venv\Scripts\activate

# 2. 进入源码目录
cd src

# 3. 启动服务器
python app.py
```

## 🎯 访问页面

### 主页 (动作捕捉功能)
http://localhost:5000

### 3D 预览演示
http://localhost:5000/viewer

## ✨ 功能说明

### 3D Viewer 页面
- 加载塞尔凯特2模型
- 播放"One More Last Time"舞蹈
- 音频与动作完美同步
- 进度条控制
- FPS显示
- 空格键暂停/播放

### 主页功能
- 图片/视频上传
- 摄像头录制
- MediaPipe 高精度动作捕捉
- VMD 文件导出
- 滑步修复

## ⚙️ 系统要求

- Windows 10/11 或 Linux/macOS
- 支持 WebGPU 的现代浏览器 (Chrome 113+, Edge 113+, Safari 17+)
- Python 3.8+

## 📁 项目结构

```
AuraMotion/
├── src/                  # 后端代码
│   ├── app.py           # Flask 服务器
│   ├── pose_detector.py # 动作捕捉
│   ├── vmd_exporter.py  # VMD 导出
│   └── video_processor.py # 视频处理
├── static/              # 静态资源
│   ├── css/            # 样式
│   ├── js/             # JavaScript
│   ├── models/         # PMX 模型
│   ├── animations/     # VMD 动画
│   └── audios/         # 音频文件
├── templates/          # HTML 页面
├── uploads/            # 上传目录
├── outputs/            # 输出目录
└── requirements.txt    # 依赖列表
```
