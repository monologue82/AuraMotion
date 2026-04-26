let currentTaskId = null;
let isPlaying = false;
let videoElement = null;
let mediaRecorder = null;
let recordedChunks = [];

// 3D Engine 相关
let engine = null;
let model = null;
let animationDuration = 0;
let animationProgress = { current: 0, duration: 0, percentage: 0 };
let rezeAudio = null;
let rezeIsPlaying = false;
let rezeIsPaused = false;

// 骨骼预览相关
let skeletonUpdateInterval = null;
let isCapturing = false;

// DOM 元素
const sidebar = document.getElementById('sidebar');
const sidebarToggle = document.getElementById('sidebarToggle');
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const processBtn = document.getElementById('processBtn');
const progressContainer = document.getElementById('progressContainer');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const frameInfo = document.getElementById('frameInfo');
const skeletonPreview = document.getElementById('skeletonPreview');
const skeletonCanvas = document.getElementById('skeletonCanvas');
const skeletonPlaceholder = skeletonPreview?.querySelector('.skeleton-placeholder');
const captureBadge = document.getElementById('captureBadge');
const rezeCanvas = document.getElementById('rezeCanvas');
const previewCanvas = document.getElementById('previewCanvas');
const playbackControls = document.getElementById('playbackControls');
const playBtn = document.getElementById('playBtn');
const stopBtn = document.getElementById('stopBtn');
const switchViewBtn = document.getElementById('switchViewBtn');
const timelineSlider = document.getElementById('timelineSlider');
const timeDisplay = document.getElementById('timeDisplay');
const downloadBtn = document.getElementById('downloadBtn');
const tabBtns = document.querySelectorAll('.tab-btn');
const tabContents = document.querySelectorAll('.tab-content');
const startCameraBtn = document.getElementById('startCamera');
const recordBtn = document.getElementById('recordBtn');
const stopRecordBtn = document.getElementById('stopRecordBtn');
const cameraPreview = document.getElementById('cameraPreview');

// 模型选择相关元素
const modelTabs = document.querySelectorAll('.model-tabs .tab-btn');
const modelTabContents = document.querySelectorAll('.model-selector .tab-content');
const presetModel = document.getElementById('presetModel');
const customModelInput = document.getElementById('customModelInput');
const customModelInfo = document.getElementById('customModelInfo');
const customModelName = document.getElementById('customModelName');

// 侧边栏切换
sidebarToggle?.addEventListener('click', () => {
    sidebar?.classList.toggle('collapsed');
});

// 标签页切换
tabBtns.forEach(btn => {
    btn?.addEventListener('click', () => {
        const tabId = btn.dataset.tab;

        tabBtns.forEach(b => b?.classList.remove('active'));
        tabContents.forEach(c => c?.classList.remove('active'));

        btn?.classList.add('active');
        document.getElementById(`${tabId}Tab`)?.classList.add('active');
    });
});

// 模型选择标签页切换
modelTabs.forEach(btn => {
    btn?.addEventListener('click', () => {
        const tabId = btn.dataset.tab;

        modelTabs.forEach(b => b?.classList.remove('active'));
        modelTabContents.forEach(c => c?.classList.remove('active'));

        btn?.classList.add('active');
        document.getElementById(`${tabId}Tab`)?.classList.add('active');

        saveModelChoice();
    });
});

// 预设模型选择
presetModel?.addEventListener('change', () => {
    saveModelChoice();
});

// 自定义模型上传
customModelInput?.addEventListener('change', (e) => {
    if (e.target?.files?.length > 0) {
        const file = e.target.files[0];
        if (customModelName) customModelName.textContent = file.name;
        if (customModelInfo) customModelInfo.style.display = 'block';
        saveModelChoice();
    }
});

// 保存模型选择到本地存储
function saveModelChoice() {
    const activeTabBtn = document.querySelector('.model-tabs .tab-btn.active');
    const activeTab = activeTabBtn?.dataset?.tab || 'preset';
    let modelChoice = {
        type: activeTab
    };

    if (activeTab === 'preset') {
        modelChoice.model = presetModel?.value || '塞尔凯特';
    } else if (activeTab === 'custom') {
        if (customModelInput?.files?.length > 0) {
            modelChoice.file = customModelInput.files[0].name;
        }
    }

    localStorage.setItem('auramotion_model', JSON.stringify(modelChoice));
}

// 从本地存储加载模型选择
function loadModelChoice() {
    const saved = localStorage.getItem('auramotion_model');
    if (!saved) return;

    try {
        const modelChoice = JSON.parse(saved);

        if (modelChoice.type === 'preset') {
            document.querySelector('.model-tabs .tab-btn[data-tab="preset"]')?.click();
            if (presetModel) presetModel.value = modelChoice.model;
        } else if (modelChoice.type === 'custom') {
            document.querySelector('.model-tabs .tab-btn[data-tab="custom"]')?.click();
        }
    } catch (e) {
        console.error('Failed to load model choice:', e);
    }
}

// 文件上传处理
uploadArea?.addEventListener('click', () => {
    fileInput?.click();
});

uploadArea?.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea?.classList.add('drag-over');
});

uploadArea?.addEventListener('dragleave', () => {
    uploadArea?.classList.remove('drag-over');
});

uploadArea?.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea?.classList.remove('drag-over');

    if (e.dataTransfer?.files?.length > 0) {
        handleFile(e.dataTransfer.files[0]);
    }
});

fileInput?.addEventListener('change', (e) => {
    if (e.target?.files?.length > 0) {
        handleFile(e.target.files[0]);
    }
});

function handleFile(file) {
    const validTypes = ['video/', 'image/'];
    const isValid = validTypes.some(type => file.type.startsWith(type));

    if (!isValid) {
        alert('请上传视频或图片文件');
        return;
    }

    if (fileName) fileName.textContent = file.name;
    if (fileInfo) fileInfo.style.display = 'block';
    if (processBtn) processBtn.disabled = false;
}

// 获取模型数据
function getModelData() {
    const activeTabBtn = document.querySelector('.model-tabs .tab-btn.active');
    const activeTab = activeTabBtn?.dataset?.tab || 'preset';
    let modelData = {
        type: activeTab
    };

    if (activeTab === 'preset') {
        modelData.model = presetModel?.value || '塞尔凯特';
    } else if (activeTab === 'custom') {
        if (customModelInput?.files?.length > 0) {
            modelData.file = customModelInput.files[0];
        }
    }

    return modelData;
}

// 处理按钮点击
processBtn?.addEventListener('click', async () => {
    if (!fileInput?.files?.length) {
        alert('请先选择文件');
        return;
    }

    const mode = document.querySelector('input[name="mode"]:checked')?.value || 'full';
    const quality = document.querySelector('input[name="quality"]:checked')?.value || 'high';
    const modelData = getModelData();

    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    formData.append('mode', mode);

    if (modelData.type === 'preset') {
        formData.append('model_name', modelData.model);
    } else if (modelData.type === 'custom' && modelData.file) {
        formData.append('model_file', modelData.file);
    }

    try {
        const uploadResponse = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const uploadData = await uploadResponse.json();
        currentTaskId = uploadData.task_id;

        // 开始处理
        await fetch('/api/process', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                task_id: currentTaskId,
                mode: mode,
                model_type: modelData.type,
                model_name: modelData.model,
                quality: quality
            })
        });

        // 显示进度条和骨骼预览
        if (progressContainer) progressContainer.style.display = 'block';
        if (processBtn) processBtn.disabled = true;

        // 隐藏Reze Canvas，显示骨骼预览
        if (rezeCanvas) rezeCanvas.style.display = 'none';
        if (skeletonPreview) skeletonPreview.style.display = 'flex';

        // 隐藏占位符，显示骨骼预览
        if (skeletonPlaceholder) skeletonPlaceholder.style.display = 'none';
        if (skeletonCanvas) skeletonCanvas.style.display = 'block';
        if (captureBadge) captureBadge.style.display = 'block';
        isCapturing = true;

        // 启动骨骼预览更新
        startSkeletonPreview();

        // 轮询状态
        pollStatus();

    } catch (error) {
        console.error('处理失败:', error);
        alert('处理失败，请重试');
    }
});

// 开始骨骼预览更新
function startSkeletonPreview() {
    if (skeletonUpdateInterval) {
        clearInterval(skeletonUpdateInterval);
    }

    let updateInterval = 200;

    skeletonUpdateInterval = setInterval(async () => {
        if (!isCapturing || !currentTaskId) return;

        try {
            const response = await fetch(`/api/status/${currentTaskId}`);
            const status = await response.json();

            if (status.latest_frame) {
                updateSkeletonPreview(status.latest_frame);
            }

            if (status.total_frames > 0) {
                if (frameInfo) frameInfo.textContent = `帧: ${status.current_frame} / ${status.total_frames}`;

                if (status.total_frames > 1000) {
                    updateInterval = 500;
                }
            }

        } catch (error) {
            console.error('获取骨骼预览失败:', error);
        }
    }, updateInterval);
}

// 更新骨骼预览
function updateSkeletonPreview(frameUrl) {
    if (!skeletonCanvas) return;
    const ctx = skeletonCanvas.getContext('2d');
    if (!ctx) return;

    const img = new Image();

    if (img.src === frameUrl && img.complete) {
        return;
    }

    img.onload = () => {
        if (!skeletonPreview) return;
        const containerWidth = skeletonPreview.clientWidth;
        const containerHeight = skeletonPreview.clientHeight;

        // 调整 canvas 大小以匹配容器
        skeletonCanvas.width = containerWidth;
        skeletonCanvas.height = containerHeight;

        const scale = Math.min(containerWidth / img.width,
                               containerHeight / img.height);
        const x = (containerWidth - img.width * scale) / 2;
        const y = (containerHeight - img.height * scale) / 2;

        ctx.clearRect(0, 0, skeletonCanvas.width, skeletonCanvas.height);
        ctx.drawImage(img, x, y, img.width * scale, img.height * scale);
    };

    img.src = frameUrl;
}

// 停止骨骼预览更新
function stopSkeletonPreview() {
    if (skeletonUpdateInterval) {
        clearInterval(skeletonUpdateInterval);
        skeletonUpdateInterval = null;
    }
    isCapturing = false;

    if (skeletonPreview) skeletonPreview.style.display = 'none';
    if (captureBadge) captureBadge.style.display = 'none';

    if (skeletonPlaceholder) skeletonPlaceholder.style.display = 'flex';
}

async function pollStatus() {
    try {
        const response = await fetch(`/api/status/${currentTaskId}`);
        const status = await response.json();

        if (progressFill) progressFill.style.width = `${status.progress}%`;
        if (progressText) progressText.textContent = getStatusText(status);

        if (status.status === 'completed') {
            stopSkeletonPreview();
            onProcessingComplete(status);
        } else if (status.status === 'error') {
            stopSkeletonPreview();
            alert(`处理错误: ${status.error}`);
            if (progressContainer) progressContainer.style.display = 'none';
            if (processBtn) processBtn.disabled = false;
        } else if (status.status === 'processing') {
            setTimeout(pollStatus, 500);
        }

    } catch (error) {
        console.error('获取状态失败:', error);
        setTimeout(pollStatus, 1000);
    }
}

function getStatusText(status) {
    switch (status.status) {
        case 'uploaded': return '已上传，准备处理...';
        case 'processing': return `骨骼捕捉中... ${status.progress}%`;
        case 'completed': return '处理完成！';
        case 'error': return '处理出错';
        default: return '准备中...';
    }
}

function onProcessingComplete(status) {
    stopSkeletonPreview();

    if (progressContainer) progressContainer.style.display = 'none';
    if (processBtn) processBtn.disabled = false;

    if (rezeCanvas) rezeCanvas.style.display = 'flex';

    if (status.vmd_file) {
        if (downloadBtn) {
            downloadBtn.href = status.vmd_file;
            downloadBtn.style.display = 'inline-block';
        }
    }

    if (playbackControls) playbackControls.style.display = 'flex';

    if (status.vmd_file) {
        init3DPreview(status);
    }
}

// 切换视图
switchViewBtn?.addEventListener('click', () => {
    if (!skeletonPreview || !rezeCanvas) return;

    if (skeletonPreview.style.display === 'none' && rezeCanvas.style.display === 'block') {
        rezeCanvas.style.display = 'none';
        skeletonPreview.style.display = 'block';
        switchViewBtn.querySelector('.icon')?.classList.replace('fa-cube', 'fa-person-rays');
    } else {
        skeletonPreview.style.display = 'none';
        rezeCanvas.style.display = 'block';
        switchViewBtn.querySelector('.icon')?.classList.replace('fa-person-rays', 'fa-cube');
    }
});

// 初始化3D预览
async function init3DPreview(status) {
    try {
        if (engine) {
            engine = null;
            model = null;
        }

        const { Engine, Vec3 } = await import('/dist/reze-viewer.mjs');

        console.log('[3D Preview] Initializing Reze Engine...');

        engine = new Engine(previewCanvas, {
            camera: { distance: 31.5, target: new Vec3(0, 11.5, 0) },
            bloom: { color: new Vec3(0.9, 0.3, 0.6) }
        });

        await engine.init();
        console.log('[3D Preview] Engine initialized');

        const modelData = getModelData();
        let modelPath;

        if (modelData.type === 'custom' && modelData.file) {
            modelPath = `/static/models/custom/${modelData.file.name}`;
        } else {
            const modelPaths = {
                '塞尔凯特': '/static/models/塞尔凯特/塞尔凯特.pmx',
                '塞勒涅': '/static/models/塞勒涅/塞勒涅.pmx',
                'reze': '/static/models/reze/reze.pmx',
                '塞尔凯特2': '/static/models/塞尔凯特2/塞尔凯特2.pmx'
            };
            modelPath = modelPaths[modelData.model] || modelPaths['塞尔凯特'];
        }

        console.log('[3D Preview] Loading model:', modelPath);
        model = await engine.loadModel('model', modelPath);
        console.log('[3D Preview] Model loaded');

        engine.setMaterialPresets('model', {
            eye: ['眼睛', '眼白', '目白', '右瞳', '左瞳', '眉毛'],
            face: ['脸', 'face01'],
            body: ['皮肤', 'skin'],
            hair: ['头发', 'hair_f'],
            cloth_smooth: ['衣服', '裙子', '裙带', '裙布', '外套', '外套饰', '裤子', '腿环', '发饰', '鞋子', 'shirt', 'shoes', 'shorts', 'trigger', 'dress', 'hair_accessory', 'cloth01_shoes'],
            stockings: ['袜子', 'stockings'],
            metal: ['metal01', 'earring']
        });

        engine.addGround({
            diffuseColor: new Vec3(1, 0.3, 0.6)
        });

        console.log('[3D Preview] Loading animation:', status.vmd_file);
        await model.loadVmd('m1', status.vmd_file);
        console.log('[3D Preview] Animation loaded');

        engine.runRenderLoop(() => {
            updateAnimationProgress3D();
        });

        model.show('m1');

        try {
            engine.resetPhysics();
        } catch (e) {
            console.warn('[3D Preview] Physics reset failed:', e);
        }

        const prog = model.getAnimationProgress();
        animationDuration = prog.duration;
        animationProgress = {
            current: prog.current,
            duration: prog.duration,
            percentage: prog.percentage
        };

        if (timelineSlider) timelineSlider.max = animationDuration;
        updateTimeDisplay3D();

        if (videoElement) {
            videoElement.pause();
            videoElement = null;
        }
        if (previewCanvas) previewCanvas.style.display = 'block';

        console.log('[3D Preview] Initialization complete!');

    } catch (error) {
        console.error('[3D Preview] Initialization failed:', error);
        alert('3D预览初始化失败: ' + error.message);
    }
}

// 更新3D动画进度
function updateAnimationProgress3D() {
    if (!model || !rezeIsPlaying || rezeIsPaused) return;

    const prog = model.getAnimationProgress();
    animationProgress = {
        current: prog.current,
        duration: prog.duration,
        percentage: prog.percentage
    };

    if (rezeAudio) {
        const diff = Math.abs(rezeAudio.currentTime - prog.current);
        if (diff > 0.1) {
            rezeAudio.currentTime = prog.current;
        }
    }

    if (timelineSlider) timelineSlider.value = animationProgress.current;
    updateTimeDisplay3D();
}

// 更新时间显示
function updateTimeDisplay3D() {
    const current = formatTime(animationProgress.current);
    const total = formatTime(animationDuration || 0);
    if (timeDisplay) timeDisplay.textContent = `${current} / ${total}`;
}

// 播放3D动画
function play3D() {
    if (!engine || !model) return;

    const prog = model.getAnimationProgress();

    if (prog.paused) {
        if (rezeAudio) {
            rezeAudio.currentTime = prog.current;
            rezeAudio.play().catch(err => console.warn('Audio play error:', err));
        }
        model.play();
        rezeIsPlaying = true;
        rezeIsPaused = false;
        updatePlayButton3D();
        return;
    }

    if (prog.playing) return;

    if (rezeAudio) {
        const atEnd = prog.duration > 0 && prog.current >= prog.duration - 0.001;
        rezeAudio.currentTime = atEnd ? 0 : prog.current;
        rezeAudio.play().catch(err => console.warn('Audio play error:', err));
    }

    const atEnd = prog.duration > 0 && prog.current >= prog.duration - 0.001;
    if (atEnd) model.seek(0);
    model.play();
    rezeIsPlaying = true;
    rezeIsPaused = false;
    updatePlayButton3D();
}

// 暂停3D动画
function pause3D() {
    if (!engine) return;
    model.pause();
    if (rezeAudio) rezeAudio.pause();
    rezeIsPaused = true;
    rezeIsPlaying = false;
    updatePlayButton3D();
}

// 更新播放按钮
function updatePlayButton3D() {
    const icon = playBtn?.querySelector('.icon');
    if (rezeIsPlaying && !rezeIsPaused) {
        icon?.classList.replace('fa-play', 'fa-pause');
    } else {
        icon?.classList.replace('fa-pause', 'fa-play');
    }
}

// 播放控制
playBtn?.addEventListener('click', () => {
    if (model) {
        if (rezeIsPlaying && !rezeIsPaused) {
            pause3D();
        } else {
            play3D();
        }
    } else if (videoElement) {
        if (isPlaying) {
            videoElement.pause();
            playBtn?.querySelector('.icon')?.classList.replace('fa-pause', 'fa-play');
        } else {
            videoElement.play();
            playBtn?.querySelector('.icon')?.classList.replace('fa-play', 'fa-pause');
        }
        isPlaying = !isPlaying;
    }
});

stopBtn?.addEventListener('click', () => {
    if (model) {
        pause3D();
        model.seek(0);
        animationProgress.current = 0;
        if (timelineSlider) timelineSlider.value = 0;
        updateTimeDisplay3D();
        if (rezeAudio) {
            rezeAudio.currentTime = 0;
        }
        updatePlayButton3D();
    } else if (videoElement) {
        videoElement.pause();
        videoElement.currentTime = 0;
        isPlaying = false;
        playBtn?.querySelector('.icon')?.classList.replace('fa-pause', 'fa-play');
    }
});

timelineSlider?.addEventListener('input', (e) => {
    const value = parseFloat(e.target.value);

    if (model) {
        model.seek(value);
        animationProgress.current = value;
        if (rezeAudio) {
            rezeAudio.currentTime = value;
        }
        updateTimeDisplay3D();
    } else if (videoElement) {
        videoElement.currentTime = value;
    }
});

function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// 摄像头功能
startCameraBtn?.addEventListener('click', async () => {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
        if (cameraPreview) {
            cameraPreview.srcObject = stream;
            cameraPreview.style.display = 'block';
            cameraPreview.play();
        }

        if (startCameraBtn) startCameraBtn.disabled = true;
        if (recordBtn) recordBtn.disabled = false;
    } catch (error) {
        alert('无法访问摄像头: ' + error.message);
    }
});

recordBtn?.addEventListener('click', () => {
    if (!cameraPreview?.srcObject) return;

    recordedChunks = [];
    mediaRecorder = new MediaRecorder(cameraPreview.srcObject);

    mediaRecorder.ondataavailable = (e) => {
        if (e.data?.size > 0) {
            recordedChunks.push(e.data);
        }
    };

    mediaRecorder.onstop = () => {
        const blob = new Blob(recordedChunks, { type: 'video/webm' });
        const file = new File([blob], 'recording.webm', { type: 'video/webm' });

        if (fileName) fileName.textContent = '摄像头录制视频';
        if (fileInfo) fileInfo.style.display = 'block';
        if (processBtn) processBtn.disabled = false;

        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(file);
        if (fileInput) fileInput.files = dataTransfer.files;
    };

    mediaRecorder.start();
    if (recordBtn) recordBtn.disabled = true;
    if (stopRecordBtn) stopRecordBtn.disabled = false;
});

stopRecordBtn?.addEventListener('click', () => {
    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
        mediaRecorder.stop();
        if (recordBtn) recordBtn.disabled = false;
        if (stopRecordBtn) stopRecordBtn.disabled = true;
    }
});

// 3D预览演示链接处理
const viewerLink = document.querySelector('.viewer-link');
if (viewerLink) {
    viewerLink.addEventListener('click', (e) => {
        e.preventDefault();

        const activeTabBtn = document.querySelector('.model-tabs .tab-btn.active');
        const activeTab = activeTabBtn?.dataset?.tab || 'preset';
        let modelData = {
            type: activeTab
        };

        if (activeTab === 'preset') {
            modelData.model = presetModel?.value || '塞尔凯特';
        } else if (activeTab === 'custom') {
            if (customModelInput?.files?.length > 0) {
                modelData.type = 'preset';
                modelData.model = '塞尔凯特';
            }
        }

        const baseUrl = viewerLink.getAttribute('href');
        const urlParams = new URLSearchParams();
        urlParams.append('model_type', modelData.type);
        urlParams.append('model_name', modelData.model);

        const fullUrl = `${baseUrl}?${urlParams.toString()}`;
        window.location.href = fullUrl;
    });
}

// 页面加载时加载保存的模型选择
window.addEventListener('DOMContentLoaded', loadModelChoice);