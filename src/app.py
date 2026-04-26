from flask import Flask, render_template, send_from_directory, request, jsonify
import os
import tempfile
import uuid
import threading
import time
from video_processor import VideoProcessor
from pose_detector import PoseDetector
from vmd_exporter import VMDExporter

app = Flask(__name__)

app.template_folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates')
app.static_folder = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static')

tasks = {}

def process_task(task_id, file_path, mode, quality='medium', model_type='preset', model_name='塞尔凯特', model_file=None):
    try:
        tasks[task_id]['status'] = 'processing'
        tasks[task_id]['progress'] = 0
        tasks[task_id]['current_frame'] = 0
        tasks[task_id]['total_frames'] = 0

        processor = VideoProcessor()
        detector = PoseDetector(mode=mode, quality=quality, use_gpu=True)
        exporter = VMDExporter()

        if quality == 'fast':
            process_method = detector.process_video_fast
        else:
            process_method = detector.process_video

        if processor.is_image(file_path):
            import cv2
            image = cv2.imread(file_path)
            annotated_image, result_data = detector.process_image(image)

            output_dir = os.path.join(app.static_folder, 'processed', task_id)
            os.makedirs(output_dir, exist_ok=True)
            annotated_path = os.path.join(output_dir, 'annotated.jpg')
            cv2.imwrite(annotated_path, annotated_image)

            vmd_path = os.path.join(output_dir, 'pose.vmd')
            exporter.export_pose_vmd(result_data, vmd_path)

            model_info = {
                'type': model_type,
                'name': model_name,
                'file': model_file
            }

            tasks[task_id]['status'] = 'completed'
            tasks[task_id]['progress'] = 100
            tasks[task_id]['current_frame'] = 1
            tasks[task_id]['total_frames'] = 1
            tasks[task_id]['latest_frame'] = f'/static/processed/{task_id}/annotated.jpg'
            tasks[task_id]['type'] = 'image'
            tasks[task_id]['annotated_image'] = f'/static/processed/{task_id}/annotated.jpg'
            tasks[task_id]['vmd_file'] = f'/static/processed/{task_id}/pose.vmd'
            tasks[task_id]['model_info'] = model_info

        elif processor.is_video(file_path):
            output_dir = os.path.join(app.static_folder, 'processed', task_id)
            os.makedirs(output_dir, exist_ok=True)

            video_info = processor.get_video_info(file_path)
            tasks[task_id]['total_frames'] = video_info['frame_count']
            tasks[task_id]['video_info'] = video_info

            def progress_callback(current, total):
                tasks[task_id]['progress'] = int((current / total) * 100)
                tasks[task_id]['current_frame'] = current
                if current % 10 == 0 or current == total - 1:
                    tasks[task_id]['latest_frame'] = f'/static/processed/{task_id}/frame_{current:06d}.jpg'

            results = process_method(file_path, output_dir, progress_callback)

            preview_path = os.path.join(output_dir, 'preview.mp4')
            processor.create_preview_video(output_dir, preview_path, fps=video_info['fps'])

            vmd_path = os.path.join(output_dir, 'motion.vmd')
            exporter.export_motion_vmd(results, vmd_path, fps=video_info['fps'])

            model_info = {
                'type': model_type,
                'name': model_name,
                'file': model_file
            }

            tasks[task_id]['status'] = 'completed'
            tasks[task_id]['progress'] = 100
            tasks[task_id]['current_frame'] = video_info['frame_count']
            tasks[task_id]['type'] = 'video'
            tasks[task_id]['preview_video'] = f'/static/processed/{task_id}/preview.mp4'
            tasks[task_id]['vmd_file'] = f'/static/processed/{task_id}/motion.vmd'
            tasks[task_id]['latest_frame'] = f'/static/processed/{task_id}/frame_{(video_info["frame_count"]-1):06d}.jpg'
            tasks[task_id]['model_info'] = model_info

        else:
            tasks[task_id]['status'] = 'error'
            tasks[task_id]['error'] = '不支持的文件类型'

    except Exception as e:
        tasks[task_id]['status'] = 'error'
        tasks[task_id]['error'] = str(e)
        print(f"处理错误: {e}")
        import traceback
        traceback.print_exc()

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    model_type = request.form.get('model_type', 'preset')
    model_name = request.form.get('model_name', '塞尔凯特')
    model_file = None

    if model_type == 'custom' and 'model_file' in request.files:
        model_file_obj = request.files['model_file']
        if model_file_obj.filename:
            models_dir = os.path.join(app.static_folder, 'models', 'custom')
            os.makedirs(models_dir, exist_ok=True)
            model_file = os.path.join(models_dir, f'{uuid.uuid4()}_{model_file_obj.filename}')
            model_file_obj.save(model_file)
            model_file = f'/static/models/custom/{os.path.basename(model_file)}'

    task_id = str(uuid.uuid4())

    temp_dir = os.path.join(tempfile.gettempdir(), 'auramotion')
    os.makedirs(temp_dir, exist_ok=True)
    file_path = os.path.join(temp_dir, f'{task_id}_{file.filename}')
    file.save(file_path)

    tasks[task_id] = {
        'status': 'uploaded',
        'progress': 0,
        'current_frame': 0,
        'total_frames': 0,
        'latest_frame': None,
        'file_path': file_path,
        'model_type': model_type,
        'model_name': model_name,
        'model_file': model_file,
        'created_at': time.time()
    }

    return jsonify({'task_id': task_id})

@app.route('/api/process', methods=['POST'])
def start_process():
    data = request.get_json()
    task_id = data.get('task_id')

    if not task_id or task_id not in tasks:
        return jsonify({'status': 'error', 'error': '任务不存在'}), 404

    if tasks[task_id]['status'] != 'uploaded':
        return jsonify({'status': 'error', 'error': '任务已经在处理中'}), 400

    thread = threading.Thread(target=process_task, args=(
                                  task_id,
                                  tasks[task_id]['file_path'],
                                  data.get('mode', 'full'),
                                  data.get('quality', 'medium'),
                                  tasks[task_id]['model_type'],
                                  tasks[task_id]['model_name'],
                                  tasks[task_id]['model_file']))
    thread.daemon = True
    thread.start()

    return jsonify({'status': 'processing'})

@app.route('/api/status/<task_id>')
def get_status(task_id):
    if task_id not in tasks:
        return jsonify({'status': 'error', 'error': '任务不存在'}), 404

    return jsonify(tasks[task_id])

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/viewer')
def viewer():
    return render_template('viewer.html')

@app.route('/dist/<path:path>')
def dist_files(path):
    dist_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'dist', path)
    if os.path.exists(dist_path):
        return send_from_directory(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'dist'), path)
    return 'File not found: ' + path, 404

@app.route('/static/reze-engine/<path:path>')
def reze_engine_files(path):
    full_path = os.path.join(app.static_folder, 'reze-engine', path)

    if not os.path.exists(full_path) and not path.endswith('.js'):
        js_path = full_path + '.js'
        if os.path.exists(js_path):
            return send_from_directory(os.path.join(app.static_folder, 'reze-engine'), path + '.js')

    if os.path.exists(full_path):
        return send_from_directory(os.path.join(app.static_folder, 'reze-engine'), path)

    return 'File not found: ' + path, 404

if __name__ == '__main__':
    os.makedirs(os.path.join(app.static_folder, 'processed'), exist_ok=True)
    os.makedirs(os.path.join(app.static_folder, 'models', 'custom'), exist_ok=True)
    app.run(host='0.0.0.0', port=5002, debug=False, threaded=True)