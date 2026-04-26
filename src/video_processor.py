import cv2
import numpy as np
import ffmpeg
import os
from typing import Tuple, Optional
import tempfile


class VideoProcessor:
    def __init__(self):
        self.supported_image_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
        self.supported_video_formats = ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv', '.wmv']
    
    def is_image(self, file_path: str) -> bool:
        """
        判断文件是否为图片
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.supported_image_formats
    
    def is_video(self, file_path: str) -> bool:
        """
        判断文件是否为视频
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.supported_video_formats
    
    def convert_to_mp4(self, input_path: str, output_path: Optional[str] = None) -> str:
        """
        将视频转换为MP4格式（便于处理）
        """
        if output_path is None:
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_path = os.path.join(tempfile.gettempdir(), f"{base_name}_converted.mp4")
        
        try:
            (
                ffmpeg
                .input(input_path)
                .output(output_path, vcodec='libx264', acodec='aac', strict='experimental')
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
        except Exception as e:
            # 如果ffmpeg失败，尝试使用OpenCV
            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise ValueError(f"无法打开视频文件: {input_path}")
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                out.write(frame)
            
            cap.release()
            out.release()
        
        return output_path
    
    def get_video_info(self, video_path: str) -> dict:
        """
        获取视频信息
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")
        
        info = {
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'frame_count': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'duration': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 0
        }
        
        cap.release()
        return info
    
    def extract_frame(self, video_path: str, frame_idx: int = 0) -> Optional[np.ndarray]:
        """
        提取视频指定帧
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        cap.release()
        
        return frame if ret else None
    
    def resize_image(self, image: np.ndarray, max_size: int = 1920) -> np.ndarray:
        """
        调整图片大小以提高性能
        """
        h, w = image.shape[:2]
        if max(h, w) <= max_size:
            return image
        
        scale = max_size / max(h, w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    def create_preview_video(self, frames_dir: str, output_path: str, fps: float = 30.0):
        """
        从标注帧创建预览视频
        """
        frame_files = sorted([f for f in os.listdir(frames_dir) if f.endswith('.jpg')])
        
        if not frame_files:
            return
        
        first_frame = cv2.imread(os.path.join(frames_dir, frame_files[0]))
        h, w = first_frame.shape[:2]
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (w, h))
        
        for frame_file in frame_files:
            frame = cv2.imread(os.path.join(frames_dir, frame_file))
            out.write(frame)
        
        out.release()
