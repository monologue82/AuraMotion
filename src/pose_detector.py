import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.core import base_options
import numpy as np
from typing import Dict, List, Tuple, Optional
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import queue


class PoseDetector:
    def __init__(self, mode: str = "full", quality: str = "high", use_gpu: bool = True):
        """
        初始化姿势检测器
        mode: "full" 全身模式, "half" 半身模式
        quality: "high" 高质量, "medium" 中等质量, "fast" 快速
        use_gpu: 是否使用 GPU 加速
        """
        self.mode = mode
        self.quality = quality
        self.use_gpu = use_gpu

        project_root = os.path.dirname(os.path.dirname(__file__))
        model_dir = os.path.join(project_root, 'models', 'mediapipe')

        self.pose_model_path = os.path.join(model_dir, 'pose_landmarker_full.task')
        self.hand_model_path = os.path.join(model_dir, 'hand_landmarker.task')
        self.face_model_path = os.path.join(model_dir, 'face_landmarker.task')

        # 根据质量设置运行模式
        if quality == "fast":
            pose_num_poses = 1
            hand_num_hands = 2
            face_num_faces = 1
        elif quality == "medium":
            pose_num_poses = 1
            hand_num_hands = 2
            face_num_faces = 1
        else:  # high
            pose_num_poses = 1
            hand_num_hands = 2
            face_num_faces = 1

        # 尝试创建 GPU 代理
        delegate = None
        if use_gpu:
            try:
                from mediapipe.tasks.python.core import gpu
                gpu_delegate = gpu.GpuDelegate()
                delegate = gpu_delegate
                print("[GPU] 成功初始化 GPU 加速")
            except Exception as e:
                print(f"[GPU] 无法初始化 GPU 加速: {e}")
                print("[GPU] 回退到 CPU 模式")

        # 配置基础选项
        base_options = python.BaseOptions(
            model_asset_path=self.pose_model_path,
            delegate=delegate
        )
        
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            output_segmentation_masks=False,
            num_poses=pose_num_poses,
            running_mode=vision.RunningMode.VIDEO  # 视频模式，更高效
        )
        self.pose_detector = vision.PoseLandmarker.create_from_options(options)

        # 手部检测器
        hand_base_options = python.BaseOptions(
            model_asset_path=self.hand_model_path,
            delegate=delegate
        )
        hand_options = vision.HandLandmarkerOptions(
            base_options=hand_base_options,
            num_hands=hand_num_hands,
            running_mode=vision.RunningMode.VIDEO
        )
        self.hand_detector = vision.HandLandmarker.create_from_options(hand_options)

        # 面部检测器
        face_base_options = python.BaseOptions(
            model_asset_path=self.face_model_path,
            delegate=delegate
        )
        face_options = vision.FaceLandmarkerOptions(
            base_options=face_base_options,
            num_faces=face_num_faces,
            running_mode=vision.RunningMode.VIDEO
        )
        self.face_detector = vision.FaceLandmarker.create_from_options(face_options)

        self.detection_results = []
        # 历史数据用于平滑和遮挡处理
        self.history = {
            'pose': [],
            'hands': [],
            'face': []
        }
        # 历史数据长度
        self.history_length = 5

    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        图像预处理，增强光照适应性
        """
        # 直方图均衡化，提高对比度
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        cl = clahe.apply(l)
        limg = cv2.merge((cl, a, b))
        enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)
        return enhanced

    def smooth_landmarks(self, current: List[List[float]], history: List[List[List[float]]]) -> List[List[float]]:
        """
        平滑关键点，减少抖动
        """
        if not history:
            return current

        # 使用移动平均平滑
        smoothed = []
        for i in range(len(current)):
            x = sum([h[i][0] for h in history + [current]]) / (len(history) + 1)
            y = sum([h[i][1] for h in history + [current]]) / (len(history) + 1)
            z = sum([h[i][2] for h in history + [current]]) / (len(history) + 1)
            smoothed.append([x, y, z])
        return smoothed

    def process_image(self, image: np.ndarray) -> Tuple[np.ndarray, Dict]:
        """
        处理单张图片
        """
        # 图像预处理，增强光照适应性
        enhanced_image = self.preprocess_image(image)
        rgb_image = cv2.cvtColor(enhanced_image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

        result = self.pose_detector.detect(mp_image)
        hand_result = self.hand_detector.detect(mp_image)
        face_result = self.face_detector.detect(mp_image)

        annotated_frame = self.draw_landmarks(image.copy(), result, hand_result, face_result)

        result_data = self.extract_landmarks(result, hand_result, face_result)

        # 更新历史数据
        self.update_history(result_data)

        return annotated_frame, result_data

    def update_history(self, result_data: Dict):
        """
        更新历史数据
        """
        # 转换 pose 数据为可存储格式
        if result_data['pose']:
            pose_data = []
            for lm in result_data['pose']:
                pose_data.append([lm.x, lm.y, lm.z])
            self.history['pose'].append(pose_data)
            if len(self.history['pose']) > self.history_length:
                self.history['pose'].pop(0)

        # 转换 hands 数据为可存储格式
        if result_data['hands']:
            hands_data = []
            for hand in result_data['hands']:
                hand_data = []
                for lm in hand:
                    hand_data.append([lm.x, lm.y, lm.z])
                hands_data.append(hand_data)
            self.history['hands'].append(hands_data)
            if len(self.history['hands']) > self.history_length:
                self.history['hands'].pop(0)

        # 转换 face 数据为可存储格式
        if result_data['face']:
            face_data = []
            for lm in result_data['face']:
                face_data.append([lm.x, lm.y, lm.z])
            self.history['face'].append(face_data)
            if len(self.history['face']) > self.history_length:
                self.history['face'].pop(0)

    def process_video_fast(self, video_path: str, output_dir: str, callback=None) -> List[Dict]:
        """
        快速处理视频 - 逐帧处理，确保每一帧都被处理
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        # 确保逐帧处理，不跳过任何帧
        frame_interval = 1
        print(f"[Fast Mode] Processing {total_frames} frames, interval: {frame_interval} (逐帧处理)")
        print(f"[Fast Mode] 使用 {'GPU' if self.use_gpu else 'CPU'} 加速")

        frame_count = 0
        processed_count = 0
        results = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # 逐帧处理，不跳过任何帧
            annotated_frame, result_data = self.process_image(frame)
            results.append(result_data)
            processed_count += 1

            if output_dir:
                # 保存当前帧
                output_path = os.path.join(output_dir, f"frame_{frame_count:06d}.jpg")
                cv2.imwrite(output_path, annotated_frame)

            if callback:
                callback(processed_count, total_frames)

            frame_count += 1

        cap.release()

        print(f"[Fast Mode] Processed {processed_count} frames, generated {frame_count} preview frames")

        self.detection_results = results
        return results

    def process_video(self, video_path: str, output_dir: str, callback=None) -> List[Dict]:
        """
        处理视频 - 标准版本
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        print(f"[Standard Mode] Processing {total_frames} frames")
        print(f"[Standard Mode] 使用 {'GPU' if self.use_gpu else 'CPU'} 加速")

        frame_count = 0
        results = []

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            annotated_frame, result_data = self.process_image(frame)
            results.append(result_data)

            if output_dir:
                output_path = os.path.join(output_dir, f"frame_{frame_count:06d}.jpg")
                cv2.imwrite(output_path, annotated_frame)

            if callback:
                callback(frame_count, total_frames)

            frame_count += 1

        cap.release()

        print(f"[Standard Mode] Processed {frame_count} frames")

        self.detection_results = results
        return results

    def process_video_threaded(self, video_path: str, output_dir: str, callback=None, num_threads=4) -> List[Dict]:
        """
        多线程处理视频 - 使用线程池并行处理
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频文件: {video_path}")

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # 预读取所有帧
        frames = []
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frames.append(frame)
        cap.release()

        total_frames = len(frames)

        print(f"[Threaded Mode] Processing {total_frames} frames with {num_threads} threads")
        print(f"[Threaded Mode] 使用 {'GPU' if self.use_gpu else 'CPU'} 加速")

        def process_frame(args):
            idx, frame = args
            annotated_frame, result_data = self.process_image(frame)
            return idx, annotated_frame, result_data

        # 使用线程池处理
        results = [None] * total_frames
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = {executor.submit(process_frame, (i, frame)): i
                      for i, frame in enumerate(frames)}

            completed = 0
            for future in as_completed(futures):
                idx, annotated_frame, result_data = future.result()
                results[idx] = result_data

                if output_dir:
                    output_path = os.path.join(output_dir, f"frame_{idx:06d}.jpg")
                    cv2.imwrite(output_path, annotated_frame)

                completed += 1
                if callback:
                    callback(completed, total_frames)

        # 清理内存
        del frames

        self.detection_results = results
        return results

    def draw_landmarks(self, image: np.ndarray, pose_result, hand_result, face_result) -> np.ndarray:
        """
        绘制关键点
        """
        h, w = image.shape[:2]

        # 绘制姿势关键点
        if pose_result.pose_landmarks:
            pose_landmarks = pose_result.pose_landmarks[0]
            connections = mp.solutions.pose.POSE_CONNECTIONS

            # 绘制连接线
            for connection in connections:
                start_idx = connection[0]
                end_idx = connection[1]
                start_point = pose_landmarks[start_idx]
                end_point = pose_landmarks[end_idx]

                start_x, start_y = int(start_point.x * w), int(start_point.y * h)
                end_x, end_y = int(end_point.x * w), int(end_point.y * h)

                cv2.line(image, (start_x, start_y), (end_x, end_y),
                        (0, 255, 0), 2, cv2.LINE_AA)

            # 绘制关键点
            for landmark in pose_landmarks:
                x, y = int(landmark.x * w), int(landmark.y * h)
                cv2.circle(image, (x, y), 3, (0, 0, 255), -1)

        # 绘制手部关键点
        if hand_result.hand_landmarks:
            for hand_landmarks in hand_result.hand_landmarks:
                for landmark in hand_landmarks:
                    x, y = int(landmark.x * w), int(landmark.y * h)
                    cv2.circle(image, (x, y), 2, (255, 0, 0), -1)

        # 绘制面部关键点
        if face_result.face_landmarks:
            for landmark in face_result.face_landmarks[0]:
                x, y = int(landmark.x * w), int(landmark.y * h)
                cv2.circle(image, (x, y), 1, (0, 255, 255), -1)

        return image

    def extract_landmarks(self, pose_result, hand_result, face_result) -> Dict:
        """
        提取关键点数据
        """
        result_data = {
            'pose': None,
            'hands': [],
            'face': []
        }

        if pose_result.pose_landmarks:
            result_data['pose'] = pose_result.pose_landmarks[0]
        else:
            # 遮挡处理：使用历史数据预测
            if self.history['pose']:
                # 使用最近的历史数据作为预测
                latest_pose = self.history['pose'][-1]
                # 这里可以添加更复杂的预测算法
                result_data['pose'] = latest_pose

        if hand_result.hand_landmarks:
            result_data['hands'] = hand_result.hand_landmarks
        else:
            # 遮挡处理：使用历史数据预测
            if self.history['hands']:
                latest_hands = self.history['hands'][-1]
                result_data['hands'] = latest_hands

        if face_result.face_landmarks:
            result_data['face'] = face_result.face_landmarks[0]
        else:
            # 遮挡处理：使用历史数据预测
            if self.history['face']:
                latest_face = self.history['face'][-1]
                result_data['face'] = latest_face

        return result_data

    def get_landmarks_3d(self, result_data: Dict) -> Dict:
        """
        获取3D关键点数据
        """
        landmarks = {}

        if result_data['pose']:
            landmarks['body'] = []
            if isinstance(result_data['pose'], list):
                # 处理预测的数据
                landmarks['body'] = result_data['pose']
            else:
                for lm in result_data['pose']:
                    landmarks['body'].append([lm.x, lm.y, lm.z])

        if result_data['hands']:
            landmarks['hands'] = []
            for hand_landmarks in result_data['hands']:
                hand = []
                if isinstance(hand_landmarks, list):
                    # 处理预测的数据
                    hand = hand_landmarks
                else:
                    for lm in hand_landmarks:
                        hand.append([lm.x, lm.y, lm.z])
                landmarks['hands'].append(hand)

        if result_data['face']:
            landmarks['face'] = []
            if isinstance(result_data['face'], list):
                # 处理预测的数据
                landmarks['face'] = result_data['face']
            else:
                for lm in result_data['face']:
                    landmarks['face'].append([lm.x, lm.y, lm.z])

        return landmarks