import { Engine, Vec3 } from '/dist/reze-viewer.mjs';

let engine = null;
let model = null;
let audio = null;
let isPlaying = false;
let isPaused = false;
let animationDuration = 0;
let animationProgress = { current: 0, duration: 0, percentage: 0 };
let lastFpsUpdate = 0;
let frameCount = 0;

const canvas = document.getElementById('renderCanvas');
const loadingOverlay = document.getElementById('loadingOverlay');
const errorOverlay = document.getElementById('errorOverlay');
const errorText = document.getElementById('errorText');
const controlsContainer = document.getElementById('controlsContainer');
const playBtn = document.getElementById('playBtn');
const progressSlider = document.getElementById('progressSlider');
const progressFill = document.getElementById('progressFill');
const currentTimeEl = document.getElementById('currentTime');
const totalTimeEl = document.getElementById('totalTime');
const fpsDisplay = document.getElementById('fpsDisplay');
const loadingText = document.querySelector('.loading-text');

function formatTime(seconds) {
  if (isNaN(seconds)) return '0:00';
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

function getModelInfoFromUrl() {
  const urlParams = new URLSearchParams(window.location.search);
  const modelType = urlParams.get('model_type') || 'preset';
  const modelName = urlParams.get('model_name') || '塞尔凯特';
  const modelFile = urlParams.get('model_file');
  
  return {
    type: modelType,
    name: modelName,
    file: modelFile
  };
}

function getModelPath(modelInfo) {
  if (modelInfo.type === 'custom' && modelInfo.file) {
    return modelInfo.file;
  } else {
    // 预设模型路径
    const modelPaths = {
      '塞尔凯特': '/static/models/塞尔凯特/塞尔凯特.pmx',
      '塞勒涅': '/static/models/塞勒涅/塞勒涅.pmx',
      'reze': '/static/models/reze/reze.pmx',
      '塞尔凯特2': '/static/models/塞尔凯特2/塞尔凯特2.pmx'
    };
    return modelPaths[modelInfo.name] || modelPaths['塞尔凯特'];
  }
}

function initAudio() {
  console.log('[DEBUG] Initializing audio...');
  audio = new Audio('/static/audios/One More Last Time.wav');
  audio.preload = 'auto';
  audio.setAttribute('playsinline', 'true');
  audio.setAttribute('webkit-playsinline', 'true');
  audio.volume = 1.0;
  audio.muted = false;

  audio.addEventListener('timeupdate', () => {
    if (isPlaying && model) {
      const prog = model.getAnimationProgress();
      const diff = Math.abs(audio.currentTime - prog.current);
      if (diff > 0.1) {
        model.seek(audio.currentTime);
      }
    }
  });

  audio.addEventListener('ended', () => {
    pause();
    if (model) {
      model.seek(0);
    }
    audio.currentTime = 0;
    updatePlayButton();
  });

  audio.addEventListener('loadedmetadata', () => {
    console.log('[DEBUG] Audio metadata loaded, duration:', audio.duration);
    if (animationDuration === 0) {
      animationDuration = audio.duration;
      updateProgressUI();
    }
  });

  audio.addEventListener('error', (e) => {
    console.error('[ERROR] Audio loading error:', e);
  });

  console.log('[DEBUG] Audio element created');
}

function updatePlayButton() {
  const btnIcon = playBtn.querySelector('.btn-icon');
  if (isPlaying && !isPaused) {
    btnIcon.className = 'fa-solid fa-pause btn-icon';
  } else {
    btnIcon.className = 'fa-solid fa-play btn-icon';
  }
}

function play() {
  if (!engine || !model) return;

  const prog = model.getAnimationProgress();

  if (prog.paused) {
    if (audio) {
      audio.currentTime = prog.current;
      audio.play().catch(err => console.warn('Audio play error:', err));
    }
    model.play();
    isPlaying = true;
    isPaused = false;
    updatePlayButton();
    return;
  }

  if (prog.playing) return;

  if (audio) {
    const atEnd = prog.duration > 0 && prog.current >= prog.duration - 0.001;
    audio.currentTime = atEnd ? 0 : prog.current;
    audio.play().catch(err => console.warn('Audio play error:', err));
  }

  const atEnd = prog.duration > 0 && prog.current >= prog.duration - 0.001;
  if (atEnd) model.seek(0);
  model.play();
  isPlaying = true;
  isPaused = false;
  updatePlayButton();
}

function pause() {
  if (!engine) return;
  model.pause();
  if (audio) audio.pause();
  isPaused = true;
  isPlaying = false;
  updatePlayButton();
}

function handleSeek(value) {
  if (!engine || animationDuration === 0) return;

  const seekTime = (value / 100) * animationDuration;
  model.seek(seekTime);

  if (audio) {
    audio.currentTime = seekTime;
  }

  animationProgress.current = seekTime;
  animationProgress.percentage = value;

  updateProgressUI();
}

function updateProgressUI() {
  currentTimeEl.textContent = formatTime(animationProgress.current);
  totalTimeEl.textContent = formatTime(animationDuration);
  progressSlider.value = animationProgress.percentage;
  progressFill.style.width = `${animationProgress.percentage}%`;
}

function updateAnimationProgress() {
  if (!model || !isPlaying || isPaused) return;

  const prog = model.getAnimationProgress();
  animationProgress = {
    current: prog.current,
    duration: prog.duration,
    percentage: prog.percentage
  };

  if (animationDuration === 0 && prog.duration > 0) {
    animationDuration = prog.duration;
  }

  updateProgressUI();
}

async function initEngine() {
  try {
    console.log('[DEBUG] Step 1: Creating Engine instance...');
    loadingText.textContent = 'Initializing WebGPU...';

    engine = new Engine(canvas, {
      camera: { distance: 31.5, target: new Vec3(0, 11.5, 0) },
      bloom: { color: new Vec3(0.9, 0.3, 0.6) }
    });

    console.log('[DEBUG] Step 2: Calling engine.init()...');
    loadingText.textContent = 'Initializing WebGPU...';
    await engine.init();
    console.log('[DEBUG] Step 2 complete: Engine initialized');

    console.log('[DEBUG] Step 3: Getting model info...');
    const modelInfo = getModelInfoFromUrl();
    console.log('[DEBUG] Model info:', modelInfo);

    console.log('[DEBUG] Step 4: Loading model...');
    loadingText.textContent = 'Loading model...';
    const modelPath = getModelPath(modelInfo);
    console.log('[DEBUG] Model path:', modelPath);
    model = await engine.loadModel('model', modelPath);
    console.log('[DEBUG] Step 4 complete: Model loaded');

    console.log('[DEBUG] Step 5: Setting material presets...');
    engine.setMaterialPresets('model', {
      eye: ['眼睛', '眼白', '目白', '右瞳', '左瞳', '眉毛'],
      face: ['脸', 'face01'],
      body: ['皮肤', 'skin'],
      hair: ['头发', 'hair_f'],
      cloth_smooth: ['衣服', '裙子', '裙带', '裙布', '外套', '外套饰', '裤子', '裤子0', '腿环', '发饰', '鞋子', '鞋子饰', 'shirt', 'shoes', 'shorts', 'trigger', 'dress', 'hair_accessory', 'cloth01_shoes'],
      stockings: ['袜子', 'stockings'],
      metal: ['metal01', 'earring']
    });

    console.log('[DEBUG] Step 6: Adding ground...');
    engine.addGround({
      diffuseColor: new Vec3(1, 0.3, 0.6)
    });

    console.log('[DEBUG] Step 7: Loading animation...');
    loadingText.textContent = 'Loading animation...';
    await model.loadVmd('m1', '/static/animations/test_motion.vmd');
    console.log('[DEBUG] Step 7 complete: Animation loaded');

    console.log('[DEBUG] Step 8: Starting render loop...');
    loadingText.textContent = 'Starting render loop...';
    engine.runRenderLoop(() => {
      const now = performance.now();
      frameCount++;
      if (now - lastFpsUpdate >= 1000) {
        fpsDisplay.textContent = `FPS: ${frameCount}`;
        frameCount = 0;
        lastFpsUpdate = now;
      }
      updateAnimationProgress();
    });

    console.log('[DEBUG] Step 9: Showing animation...');
    loadingText.textContent = 'Showing animation...';
    await new Promise(resolve => requestAnimationFrame(resolve));
    model.show('m1');
    await new Promise(resolve => requestAnimationFrame(resolve));

    try {
      engine.resetPhysics();
    } catch (e) {
      console.warn('[WARNING] Physics reset failed (expected if Ammo not loaded):', e);
    }

    const prog = model.getAnimationProgress();
    animationProgress = {
      current: prog.current,
      duration: prog.duration,
      percentage: prog.percentage
    };
    animationDuration = prog.duration;

    updateProgressUI();

    loadingOverlay.style.display = 'none';
    controlsContainer.style.display = 'block';
    console.log('[DEBUG] Initialization complete!');

  } catch (error) {
    console.error('[ERROR] Engine initialization failed:', error);
    console.error('[ERROR] Error stack:', error.stack);
    loadingOverlay.style.display = 'none';
    errorOverlay.style.display = 'flex';
    errorText.textContent = error instanceof Error ? error.message : '加载出错: ' + String(error);
  }
}

playBtn.addEventListener('click', () => {
  if (isPlaying && !isPaused) {
    pause();
  } else {
    play();
  }
});

progressSlider.addEventListener('input', (e) => {
  handleSeek(parseFloat(e.target.value));
});

window.addEventListener('keydown', (e) => {
  if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
  if (e.code !== 'Space' && e.key !== ' ') return;

  e.preventDefault();
  if (isPlaying && !isPaused) {
    pause();
  } else {
    play();
  }
});

async function init() {
  console.log('[DEBUG] init() started');
  initAudio();
  await initEngine();
  console.log('[DEBUG] init() complete');
}

init();
