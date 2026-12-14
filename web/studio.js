const $ = (selector) => document.querySelector(selector);
const symbols = {
  book: '<path d="M3 5c3-1 6-1 9 1 3-2 6-2 9-1v14c-3-1-6-1-9 1-3-2-6-2-9-1zM12 6v14"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  expand: '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5"/>',
  pointer: '<path d="m5 3 14 10-7 1-3 7z"/>',
  pause: '<path d="M8 5v14M16 5v14" stroke-width="3"/>',
  play: '<path d="m7 4 12 8-12 8z"/>',
  eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="2.5"/>',
  off: '<path d="m3 3 18 18M10 5c7-1 12 7 12 7a20 20 0 0 1-3 4M6 7c-2 2-4 5-4 5s4 7 10 7c2 0 4-1 5-2"/>',
  monitor:
    '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M12 17v4m-5 0h10"/>',
  phone:
    '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10 5h4m-3 14h2"/>',
  image:
    '<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="1.5"/><path d="m4 17 5-5 3 3 3-4 5 6"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  sparkle:
    '<path d="M12 3 14.4 9.6 21 12l-6.6 2.4L12 21l-2.4-6.6L3 12l6.6-2.4Z"/>',
  upload:
    '<path d="M12 15V4m-4 4 4-4 4 4M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
  copy:
    '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
  arrowLeft: '<path d="M19 12H5m6 6-6-6 6-6"/>',
  check: '<path d="m5 12 5 5L20 7"/>',
  refresh: '<path d="M21 12a9 9 0 1 1-2.64-6.36L21 8m0-5v5h-5"/>',
  trash: '<path d="M3 6h18m-2 0v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  sliders: '<path d="M4 21v-7m0-4V3m8 18v-9m0-4V3m8 18v-5m0-4V3M2 14h4m4-6h4m4 8h4"/>',
  scissors: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.12 15.88M14.47 14.48 20 20M8.12 8.12 12 12"/>',
  alert: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5m0 3.2h.01"/>'
};

function icon(name) {
  return (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    (symbols[name] || '') +
    '</svg>'
  );
}

document.querySelectorAll('[data-icon]').forEach((el) => {
  el.innerHTML = icon(el.dataset.icon);
});

/* ---------- DOM Elements ---------- */
const homeView = $('#home-view');
const detailView = $('#detail-view');
const galleryGrid = $('#gallery-grid');
const galleryCount = $('#gallery-count');
const navStudioLink = document.querySelector('[data-nav="studio"]');
const navGalleryLink = document.querySelector('[data-nav="gallery"]');
const footerTopLink = $('#footer-top-link');
const navBridge = $('#nav-bridge');
const navBridgeText = $('#nav-bridge-text');
const studioBridge = $('#studio-bridge');
const studioBridgeText = $('#studio-bridge-text');
const offlineBanner = $('#offline-banner');
const genForm = $('#gen-form');
const genPrompt = $('#gen-prompt');
const genTitle = $('#gen-title');
const genSubject = $('#gen-subject');
const genAspect = $('#gen-aspect');
const genFx = $('#gen-fx');
const genModel = $('#gen-model');
const genFile = $('#gen-file');
const uploadZone = $('#upload-zone');
const uploadEmpty = $('#upload-empty');
const uploadPreview = $('#upload-preview');
const uploadThumb = $('#upload-thumb');
const uploadName = $('#upload-name');
const uploadClear = $('#upload-clear');
const genSubmit = $('#gen-submit');
const genSubmitText = $('#gen-submit-text');
const genCopy = $('#gen-copy');
const genMessage = $('#gen-message');
const monitorOpenWork = $('#monitor-open-work');
const monitorLiveNote = $('#monitor-live-note');
const monitorLiveNoteText = $('#monitor-live-note-text');
const monitorError = $('#monitor-error');
const monitorErrorTitle = $('#monitor-error-title');
const monitorErrorCode = $('#monitor-error-code');
const monitorErrorTimer = $('#monitor-error-timer');
const monitorErrorMsg = $('#monitor-error-msg');
const monitorErrorTips = $('#monitor-error-tips');
const monitorErrorDetailWrap = $('#monitor-error-detail-wrap');
const monitorErrorDetail = $('#monitor-error-detail');
const monitorRetryBtn = $('#monitor-retry-btn');
const monitorRetryText = $('#monitor-retry-text');
const monitorUploadDraftBtn = $('#monitor-upload-draft-btn');
const monitorUploadDraftText = $('#monitor-upload-draft-text');
const monitorUploadDraftFile = $('#monitor-upload-draft-file');
const monitorDoneText = $('#monitor-done-text');
const monitorEvents = $('#monitor-events');
const monitorEventsCount = $('#monitor-events-count');
const monitorEventsList = $('#monitor-events-list');
const draftReviewBox = $('#draft-review');
const draftVersionsEl = $('#draft-versions');
const draftPreviewImg = $('#draft-preview-img');
const draftZoomBtn = $('#draft-zoom-btn');
const draftNoteEl = $('#draft-note');
const draftApproveBtn = $('#draft-approve-btn');
const draftApproveText = $('#draft-approve-text');
const draftFeedbackInput = $('#draft-feedback');
const draftReviseBtn = $('#draft-revise-btn');
const draftReviseText = $('#draft-revise-text');
const imageLightbox = $('#image-lightbox');
const lightboxImg = $('#lightbox-img');
const detailDeleteBtn = $('#detail-delete-btn');
const monitorDeleteBtn = $('#monitor-delete-btn');
const monitorDeleteText = $('#monitor-delete-text');
const monitorConvWrap = $('#monitor-conv-wrap');
const confirmDeleteDialog = $('#confirm-delete-dialog');
const confirmDeleteTitle = $('#confirm-delete-title');
const confirmDeleteTarget = $('#confirm-delete-target');
const confirmDeleteWarn = $('#confirm-delete-warn');
const confirmDeleteCancel = $('#confirm-delete-cancel');
const confirmDeleteOk = $('#confirm-delete-ok');
const confirmDeleteOkText = $('#confirm-delete-ok-text');
const layerEditToggle = $('#layer-edit-toggle');
const layerEditToggleText = $('#layer-edit-toggle-text');
const layersIntro = $('#layers-intro');
const layerEditorBar = $('#layer-editor-bar');
const layerRerenderWrap = $('#layer-rerender-wrap');
const layerRerenderMp4 = $('#layer-rerender-mp4');
const layerResetBtn = $('#layer-reset-btn');
const layerSaveBtn = $('#layer-save-btn');
const layerSaveText = $('#layer-save-text');
const layerSaveMsg = $('#layer-save-msg');
const immersive = $('#immersive');

/* ---------- App State ---------- */
const preference = matchMedia('(prefers-reduced-motion: reduce)');
let viewMode = 'home'; // 'home' | 'detail'
let currentScene = null;
let card = null;
let large = null;
let visible = [];
let layerEditMode = false;
let workingLayers = [];
let savedLayersSnapshot = [];
let dragSrcIndex = null;
let playing = !preference.matches;
let strength = 1;
let onScreen = true;

let studioConnected = false;
let serverOnline = false;
let pendingDeleteTarget = null;
let availableScenes = [];
let pickerScenes = null;
let recentJobs = [];
let activeJobId = null;
let activeJob = null;
let selectedDraftVersion = null;
let lastDraftCount = 0;
let lastCompletedScene = null;
let pollTimer = null;
let eventSource = null;
let sseConnected = false;
const notifiedStates = new Map();
let uploadedDataUrl = null;
let submitting = false;
let readingImage = false;
let imageReadVersion = 0;
let pendingSubmission = null;

function syncSubmitState() {
  genSubmit.disabled = !studioConnected || submitting || readingImage;
  genSubmitText.textContent = readingImage ? '正在读取图片…'
    : submitting ? '正在提交任务…'
    : uploadedDataUrl ? '用这张原图制作 2.5D 壁纸' : '先生成原画底图';
}

function normalizeScene(raw) {
  const baseUrl = raw.baseUrl || '';
  const fix = (rel) => {
    if (!rel) return rel;
    if (/^(https?:|data:|\/)/i.test(rel)) return rel;
    return baseUrl + rel.replace(/^\/+/, '');
  };
  return {
    ...raw,
    id: raw.id || 'featured',
    backdrop: fix(raw.backdrop),
    cover: fix(raw.cover || 'media/wallpaper.jpg'),
    movie: raw.movie ? fix(raw.movie) : null,
    downloads: raw.downloads || {
      lively: fix('media/lively-wallpaper.zip'),
      html: fix('media/wallpaper.html'),
      jpg: fix('media/wallpaper.jpg'),
      movie: raw.movie ? fix(raw.movie) : null
    },
    layers: (raw.layers || []).map((layer) => ({
      ...layer,
      src: fix(layer.src),
      thumb: fix(layer.thumb)
    }))
  };
}

function setNavActive(which) {
  navStudioLink?.classList.toggle('is-active', which === 'studio');
  navGalleryLink?.classList.toggle('is-active', which === 'gallery');
}

/* ---------- Detail View & Parallax Engine ---------- */
function updatePlaying(value) {
  playing = value;
  card?.setPlaying(value);
  large?.setPlaying(value);
  $('#drift').setAttribute('aria-pressed', String(value));
  $('#drift-icon').innerHTML = icon(value ? 'pause' : 'play');
}

function updateCount() {
  $('#count').textContent = `${visible.filter(Boolean).length} / ${visible.length} 层可见`;
}

function mountSceneDetail(rawScene) {
  if (immersive.open) immersive.close();
  const scene = normalizeScene(rawScene);
  currentScene = scene;

  if (card) {
    card.destroy();
    card = null;
  }
  if (large) {
    large.destroy();
    large = null;
  }

  $('#scene-title').textContent = scene.title;
  $('#subtitle').textContent = scene.subtitle || '';
  $('#subject').textContent = scene.subject || '分层场景';
  $('#description').textContent = scene.description || '';
  $('#hero-spec').textContent =
    scene.width +
    ' × ' +
    scene.height +
    '   /   ' +
    scene.layers.length +
    ' LAYERS';
  document.documentElement.style.setProperty(
    '--aspect',
    scene.width / scene.height
  );
  document.documentElement.style.setProperty(
    '--backdrop',
    'url("' + scene.backdrop + '")'
  );
  $('.hero-back').style.backgroundImage = 'var(--backdrop)';

  const dl = scene.downloads || {};
  if ($('#dl-lively') && dl.lively) $('#dl-lively').href = dl.lively;
  if ($('#dl-html') && dl.html) $('#dl-html').href = dl.html;
  if ($('#dl-jpg') && dl.jpg) $('#dl-jpg').href = dl.jpg;

  if (scene.movie) {
    $('#movie').href = scene.movie;
    $('#movie').hidden = false;
    $('#album-desc').textContent =
      `${scene.duration} 秒 · ${scene.fps} fps 运镜视频，适用于支持视频壁纸的手机。JPG 可用作静态壁纸。`;
  } else {
    $('#movie').hidden = true;
    $('#album-desc').textContent =
      '保存图片到相册，设为手机主屏幕或锁屏壁纸。';
  }

  card = mountParallax($('.preview-plane'), scene, $('#stage'));
  card.setStrength(strength);
  card.setPlaying(playing);
  card.setActive(viewMode === 'detail' && onScreen && !immersive.open);

  visible = scene.layers.map(() => true);
  workingLayers = cloneLayers(scene.layers);
  savedLayersSnapshot = cloneLayers(scene.layers);
  hideLayerSaveMsg();
  syncLayerEditorChrome();
  renderLayerGrid();
  updateCount();
  if (detailDeleteBtn) {
    const canDelete = serverOnline && scene.deletable !== false && scene.id !== 'featured';
    detailDeleteBtn.hidden = !canDelete;
  }
}

function cloneLayers(list) {
  return (list || []).map((l) => ({
    ...l,
    motion: l.motion ? { ...l.motion } : undefined
  }));
}

function showLayerSaveMsg(text, isError = false) {
  if (!layerSaveMsg) return;
  layerSaveMsg.textContent = text;
  layerSaveMsg.classList.toggle('is-error', isError);
  layerSaveMsg.hidden = false;
}

function hideLayerSaveMsg() {
  if (layerSaveMsg) layerSaveMsg.hidden = true;
}

function applyWorkingLayersLive() {
  if (!currentScene) return;
  currentScene.layers = cloneLayers(workingLayers);
  card?.updateLayers(currentScene.layers, visible);
  large?.updateLayers(currentScene.layers, visible);
}

function syncLayerEditorChrome() {
  if (layerEditToggle) {
    layerEditToggle.setAttribute('aria-pressed', String(layerEditMode));
  }
  if (layerEditToggleText) {
    layerEditToggleText.textContent = layerEditMode ? '完成编辑' : '编辑图层';
  }
  if (layerEditorBar) {
    layerEditorBar.hidden = !layerEditMode;
  }
  if (layersIntro) {
    layersIntro.textContent = layerEditMode
      ? '拖动卡片或使用左右箭头调整图层叠放顺序，滑动参数实时调节 Z 深度、柔焦与微动。'
      : '从远景到前景，点击图层可单独隐藏或显示。';
  }
  const canPersist = serverOnline && currentScene && currentScene.deletable !== false && currentScene.id !== 'featured';
  if (layerSaveBtn) layerSaveBtn.hidden = !canPersist;
  if (layerRerenderWrap) layerRerenderWrap.hidden = !canPersist;
}

function moveLayerItem(fromIdx, toIdx) {
  if (fromIdx === toIdx || fromIdx < 0 || toIdx < 0 || fromIdx >= workingLayers.length || toIdx >= workingLayers.length) {
    return;
  }
  const [movedLayer] = workingLayers.splice(fromIdx, 1);
  workingLayers.splice(toIdx, 0, movedLayer);
  const [movedVis] = visible.splice(fromIdx, 1);
  visible.splice(toIdx, 0, movedVis);
  applyWorkingLayersLive();
  renderLayerGrid();
  updateCount();
}

function renderLayerGrid() {
  const grid = $('#layer-grid');
  if (!grid) return;
  grid.innerHTML = '';
  grid.classList.toggle('is-editing', layerEditMode);

  workingLayers.forEach((layer, i) => {
    const item = document.createElement('article');
    item.className = 'layer-card' + (layerEditMode ? ' is-editable' : '');
    item.dataset.visible = String(visible[i]);
    item.dataset.index = String(i);
    item.draggable = layerEditMode;

    const bobY = Number(layer.motion?.bob_y || 0);
    const blurVal = Number(layer.blur_sigma || 0);
    const zVal = Math.round(Number(layer.z) || 1000);

    item.innerHTML =
      '<div class="layer-art">' +
      '<img alt="">' +
      '<span class="layer-id"></span>' +
      (layerEditMode
        ? '<div class="layer-move-group">' +
          '<button type="button" class="layer-move-btn move-left" title="向后一层（更远）" aria-label="向后移一层">←</button>' +
          '<button type="button" class="layer-move-btn move-right" title="向前一层（更近）" aria-label="向前移一层">→</button>' +
          '</div>'
        : '') +
      '<button type="button" class="eye" aria-label="切换图层显示"></button>' +
      '</div>' +
      '<div class="layer-details"><strong></strong><span class="layer-depth"></span></div>' +
      (layerEditMode
        ? '<div class="layer-controls">' +
          '<div class="layer-ctrl-row">' +
          '<div class="layer-ctrl-head"><span>Z 深度（越小越近）</span><span class="layer-ctrl-val ctrl-z-hint"></span></div>' +
          '<div class="layer-ctrl-input-line">' +
          '<input type="range" class="ctrl-z-range" min="350" max="4000" step="20" />' +
          '<input type="number" class="layer-z-num ctrl-z-num" min="250" max="6000" step="20" />' +
          '</div></div>' +
          '<div class="layer-ctrl-row">' +
          '<div class="layer-ctrl-head"><span>景深柔焦</span><span class="layer-ctrl-val ctrl-blur-val"></span></div>' +
          '<div class="layer-ctrl-input-line">' +
          '<input type="range" class="ctrl-blur-range" min="0" max="3" step="0.1" />' +
          '</div></div>' +
          '<div class="layer-ctrl-row">' +
          '<div class="layer-ctrl-head"><span>悬浮微动</span><span class="layer-ctrl-val ctrl-bob-val"></span></div>' +
          '<div class="layer-ctrl-input-line">' +
          '<input type="range" class="ctrl-bob-range" min="0" max="24" step="1" />' +
          '</div></div>' +
          (i > 0 && serverOnline && currentScene?.deletable !== false && currentScene?.id !== 'featured'
            ? '<button type="button" class="layer-split-btn ctrl-split-btn" title="自动识别该层内的多个独立元素（如不同云团/花瓣），拆分为不同 Z 深度图层">' +
              icon('scissors') +
              '<span>智能细拆此层元素</span></button>'
            : '') +
          '</div>'
        : '');

    item.querySelector('img').src = layer.thumb;
    item.querySelector('strong').textContent = layer.label;
    item.querySelector('.layer-id').textContent =
      (layerEditMode ? '⋮⋮ ' : '') + 'L' + String(i + 1).padStart(2, '0');
    const eyeBtn = item.querySelector('.eye');
    eyeBtn.innerHTML = icon(visible[i] ? 'eye' : 'off');
    const depthBadge = item.querySelector('.layer-depth');
    depthBadge.textContent = 'Z ' + zVal;

    const toggleVis = () => {
      visible[i] = !visible[i];
      card?.setLayer(i, visible[i]);
      large?.setLayer(i, visible[i]);
      item.dataset.visible = String(visible[i]);
      eyeBtn.innerHTML = icon(visible[i] ? 'eye' : 'off');
      updateCount();
    };

    eyeBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      toggleVis();
    });
    if (!layerEditMode) {
      item.style.cursor = 'pointer';
      item.addEventListener('click', toggleVis);
    } else {
      item.querySelector('.layer-art').addEventListener('click', (e) => {
        if (e.target.closest('button')) return;
        toggleVis();
      });

      const leftBtn = item.querySelector('.move-left');
      const rightBtn = item.querySelector('.move-right');
      leftBtn.disabled = i === 0;
      rightBtn.disabled = i === workingLayers.length - 1;
      leftBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        moveLayerItem(i, i - 1);
      });
      rightBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        moveLayerItem(i, i + 1);
      });

      // Prevent range sliders / number inputs from triggering card drag
      const controlsBox = item.querySelector('.layer-controls');
      controlsBox.addEventListener('pointerdown', () => {
        item.draggable = false;
      });
      const restoreDrag = () => {
        item.draggable = layerEditMode;
      };
      controlsBox.addEventListener('pointerup', restoreDrag);
      controlsBox.addEventListener('pointerleave', restoreDrag);

      const zRange = item.querySelector('.ctrl-z-range');
      const zNum = item.querySelector('.ctrl-z-num');
      const zHint = item.querySelector('.ctrl-z-hint');
      zRange.value = String(Math.min(4000, Math.max(350, zVal)));
      zNum.value = String(zVal);
      const formatZHint = (z) =>
        z <= 650 ? '极近景' : z <= 1000 ? '前景主角' : z <= 1700 ? '中景' : '远景';
      zHint.textContent = formatZHint(zVal);

      const updateZ = (rawVal) => {
        const num = Math.max(250, Math.min(6000, Number(rawVal) || 1000));
        workingLayers[i].z = num;
        depthBadge.textContent = 'Z ' + Math.round(num);
        zHint.textContent = formatZHint(num);
        applyWorkingLayersLive();
      };
      zRange.addEventListener('input', () => {
        zNum.value = zRange.value;
        updateZ(zRange.value);
      });
      zNum.addEventListener('input', () => {
        const clamped = Math.min(4000, Math.max(350, Number(zNum.value) || 1000));
        zRange.value = String(clamped);
        updateZ(zNum.value);
      });

      const blurRange = item.querySelector('.ctrl-blur-range');
      const blurOut = item.querySelector('.ctrl-blur-val');
      blurRange.value = String(blurVal);
      blurOut.textContent = blurVal > 0 ? `${blurVal.toFixed(1)}px` : '关闭';
      blurRange.addEventListener('input', () => {
        const v = Number(blurRange.value);
        workingLayers[i].blur_sigma = v > 0 ? v : 0;
        blurOut.textContent = v > 0 ? `${v.toFixed(1)}px` : '关闭';
        applyWorkingLayersLive();
      });

      const bobRange = item.querySelector('.ctrl-bob-range');
      const bobOut = item.querySelector('.ctrl-bob-val');
      bobRange.value = String(Math.min(24, Math.max(0, Math.round(bobY))));
      bobOut.textContent = bobY > 0 ? `${Math.round(bobY)}px` : '静止';
      bobRange.addEventListener('input', () => {
        const v = Number(bobRange.value);
        const prev = workingLayers[i].motion ? { ...workingLayers[i].motion } : {};
        if (v > 0) {
          workingLayers[i].motion = {
            ...prev,
            bob_y: v,
            bob_y_freq: prev.bob_y_freq || 2.0
          };
        } else {
          // The save endpoint merges motion fields. Explicitly clear this amplitude.
          prev.bob_y = 0;
          const stillHas = Object.keys(prev).some((k) =>
            ['bob_x', 'rot_deg', 'alpha_pulse'].includes(k) && Math.abs(Number(prev[k])) > 0
          );
          workingLayers[i].motion = stillHas ? prev : undefined;
        }
        bobOut.textContent = v > 0 ? `${v}px` : '静止';
        applyWorkingLayersLive();
      });

      const splitBtn = item.querySelector('.ctrl-split-btn');
      splitBtn?.addEventListener('click', async (e) => {
        e.stopPropagation();
        if (!currentScene || !layer.file) return;
        hideLayerSaveMsg();
        splitBtn.disabled = true;
        splitBtn.querySelector('span').textContent = '正在按景深细拆…';
        try {
          const res = await fetch(`/api/scenes/${encodeURIComponent(currentScene.id)}/layers/split`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ file: layer.file, groups: 'auto' })
          });
          const data = await res.json();
          if (!res.ok || !data.ok) {
            throw new Error(data.error || `HTTP ${res.status}`);
          }
          if (Array.isArray(data.scenes)) {
            availableScenes = data.scenes.map(normalizeScene);
            renderGallery();
          }
          if (data.scene) {
            const updated = normalizeScene(data.scene);
            currentScene = updated;
            workingLayers = cloneLayers(updated.layers);
            savedLayersSnapshot = cloneLayers(updated.layers);
            visible = updated.layers.map(() => true);
            if (large) {
              large.destroy();
              large = null;
            }
            if (card) {
              card.destroy();
              card = mountParallax($('.preview-plane'), updated, $('#stage'));
              card.setStrength(strength);
              card.setPlaying(playing);
              card.setActive(viewMode === 'detail' && onScreen && !immersive.open);
            }
            $('#hero-spec').textContent =
              updated.width + ' × ' + updated.height + '   /   ' + updated.layers.length + ' LAYERS';
            if ($('#dl-lively') && updated.downloads?.lively) $('#dl-lively').href = updated.downloads.lively;
            if ($('#dl-html') && updated.downloads?.html) $('#dl-html').href = updated.downloads.html;
            if ($('#dl-jpg') && updated.downloads?.jpg) $('#dl-jpg').href = updated.downloads.jpg;
            renderLayerGrid();
            updateCount();
            const k = data.split?.groups_created || 2;
            showLayerSaveMsg(`已将「${layer.label}」智能细拆为 ${k} 个独立景深图层（共 ${updated.layers.length} 层），并已同步更新壁纸包！`);
          }
        } catch (err) {
          showLayerSaveMsg(`无法细拆「${layer.label}」：${err.message}`, true);
          splitBtn.disabled = false;
          splitBtn.querySelector('span').textContent = '智能细拆此层元素';
        }
      });

      // Drag-and-drop reordering
      item.addEventListener('dragstart', (e) => {
        dragSrcIndex = i;
        item.classList.add('is-dragging');
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', String(i));
      });
      item.addEventListener('dragover', (e) => {
        if (dragSrcIndex === null || dragSrcIndex === i) return;
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
        item.classList.add('is-drop-target');
      });
      item.addEventListener('dragleave', () => {
        item.classList.remove('is-drop-target');
      });
      item.addEventListener('drop', (e) => {
        e.preventDefault();
        item.classList.remove('is-drop-target');
        if (dragSrcIndex !== null && dragSrcIndex !== i) {
          const from = dragSrcIndex;
          dragSrcIndex = null;
          moveLayerItem(from, i);
        }
      });
      item.addEventListener('dragend', () => {
        dragSrcIndex = null;
        grid.querySelectorAll('.layer-card').forEach((el) => {
          el.classList.remove('is-dragging', 'is-drop-target');
        });
      });
    }

    grid.append(item);
  });
}

layerEditToggle?.addEventListener('click', () => {
  layerEditMode = !layerEditMode;
  hideLayerSaveMsg();
  syncLayerEditorChrome();
  renderLayerGrid();
});

layerResetBtn?.addEventListener('click', () => {
  workingLayers = cloneLayers(savedLayersSnapshot);
  visible = workingLayers.map(() => true);
  applyWorkingLayersLive();
  renderLayerGrid();
  updateCount();
  showLayerSaveMsg('已恢复到上次保存的图层顺序与参数。');
});

layerSaveBtn?.addEventListener('click', async () => {
  if (!currentScene || !serverOnline || currentScene.id === 'featured') return;
  const sceneAtSubmit = currentScene;
  // Live edits replace this array, leaving the submitted revision intact.
  const submitted = currentScene.layers;
  hideLayerSaveMsg();
  layerSaveBtn.disabled = true;
  layerSaveText.textContent = '正在保存并更新壁纸包…';
  try {
    const res = await fetch(`/api/scenes/${encodeURIComponent(currentScene.id)}/layers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        layers: submitted.map((l) => ({
          file: l.file,
          label: l.label,
          z: l.z,
          blur_sigma: l.blur_sigma || 0,
          motion: l.motion || null
        })),
        rerenderVideo: Boolean(layerRerenderMp4?.checked)
      })
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    if (Array.isArray(data.scenes)) {
      availableScenes = data.scenes.map(normalizeScene);
      renderGallery();
    }
    if (currentScene !== sceneAtSubmit) return;
    const editedDuringSave = currentScene.layers !== submitted;
    if (data.scene) {
      const updated = normalizeScene(data.scene);
      currentScene = updated;
      savedLayersSnapshot = cloneLayers(updated.layers);
      if (editedDuringSave) {
        // The packager assigns asset URLs by stack position. Rebind the new URLs
        // by source identity while keeping any newer edits and visibility order.
        const assets = new Map(submitted.map((l, i) => [l.file || l.src, updated.layers[i]]));
        workingLayers = workingLayers.map(layer => {
          const saved = assets.get(layer.file || layer.src);
          return saved ? { ...layer, file: saved.file, src: saved.src, thumb: saved.thumb } : layer;
        });
      } else {
        workingLayers = cloneLayers(updated.layers);
      }
      document.documentElement.style.setProperty('--backdrop', 'url("' + updated.backdrop + '")');
      if ($('#dl-lively') && updated.downloads?.lively) $('#dl-lively').href = updated.downloads.lively;
      if ($('#dl-html') && updated.downloads?.html) $('#dl-html').href = updated.downloads.html;
      if ($('#dl-jpg') && updated.downloads?.jpg) $('#dl-jpg').href = updated.downloads.jpg;
      if (updated.movie) $('#movie').href = updated.movie;
      applyWorkingLayersLive();
      renderLayerGrid();
    }
    showLayerSaveMsg(
      (data.rerenderingVideo
        ? '已保存并更新网页与离线壁纸包！60fps MP4 视频正在后台重新渲染。'
        : '已保存！新的图层顺序、Z 值与微动参数已同步更新到 Lively ZIP 与离线 HTML 壁纸包。') +
      (editedDuringSave ? '预览中还有保存期间的修改，可再次保存。' : '')
    );
  } catch (err) {
    if (currentScene === sceneAtSubmit) showLayerSaveMsg(`保存失败：${err.message}`, true);
  } finally {
    layerSaveBtn.disabled = false;
    layerSaveText.textContent = '保存并更新壁纸包';
  }
});

/* ---------- View Routing (Home vs Artwork Detail) ---------- */
function showHome(scrollTarget = null, updateHash = true) {
  if (immersive.open) immersive.close();
  viewMode = 'home';
  detailView.hidden = true;
  homeView.hidden = false;
  card?.setActive(false);
  document.title = 'Parallax Lab · AI 视差壁纸工作室';
  footerTopLink.href = '#studio';
  footerTopLink.textContent = '返回顶部 ↑';

  const targetSection = scrollTarget === 'gallery' ? 'gallery' : 'studio';
  setNavActive(targetSection);
  if (updateHash) {
    const wantHash = '#' + targetSection;
    if (location.hash !== wantHash) {
      history.pushState(null, '', wantHash);
    }
  }
  if (scrollTarget === 'gallery') {
    requestAnimationFrame(() => {
      $('#gallery')?.scrollIntoView({ behavior: 'smooth' });
    });
  } else if (scrollTarget === 'studio') {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
}

function showDetail(scene, updateHash = true) {
  if (!scene) return;
  viewMode = 'detail';
  homeView.hidden = true;
  detailView.hidden = false;
  mountSceneDetail(scene);
  renderWorkPicker();
  document.title = `${currentScene.title} · Parallax Lab`;
  setNavActive('gallery');
  footerTopLink.href = '#preview';
  footerTopLink.textContent = '返回场景 ↑';

  if (updateHash) {
    const wantHash = '#work/' + encodeURIComponent(currentScene.id);
    if (location.hash !== wantHash) {
      history.pushState(null, '', wantHash);
    }
  }
  window.scrollTo({ top: 0, behavior: 'instant' });
  card?.setActive(true);
}

function syncRouteFromHash() {
  const hash = location.hash || '';
  if (hash.startsWith('#work/')) {
    const id = decodeURIComponent(hash.slice('#work/'.length));
    const found =
      availableScenes.find((s) => s.id === id) ||
      (currentScene?.id === id ? currentScene : availableScenes[0]);
    if (found) {
      if (viewMode !== 'detail' || currentScene?.id !== found.id) showDetail(found, false);
      return;
    }
  }
  if (hash === '#preview' || hash === '#layers' || hash === '#wallpapers') {
    if (viewMode === 'detail' && currentScene) return;
  }
  showHome(hash === '#gallery' ? 'gallery' : null, false);
}

window.addEventListener('hashchange', syncRouteFromHash);

$('#brand-home')?.addEventListener('click', (e) => {
  e.preventDefault();
  showHome('studio', true);
});
navStudioLink?.addEventListener('click', (e) => {
  e.preventDefault();
  showHome('studio', true);
});
navGalleryLink?.addEventListener('click', (e) => {
  e.preventDefault();
  showHome('gallery', true);
});
$('#back-to-gallery')?.addEventListener('click', () => {
  showHome('gallery', true);
});

/* ---------- Gallery Rendering ---------- */
function renderWorkPicker() {
  const picker = $('#work-picker');
  const list = $('#work-picker-list');
  picker.hidden = availableScenes.length < 2;
  if (pickerScenes !== availableScenes) {
    pickerScenes = availableScenes;
    const links = availableScenes.map(scene => {
      const link = document.createElement('a');
      link.className = 'work-picker-link';
      link.href = '#work/' + encodeURIComponent(scene.id);
      link.dataset.sceneId = scene.id;
      link.innerHTML =
        '<img loading="lazy" alt=""><span class="work-picker-copy"><strong></strong><small></small></span>' +
        '<span class="work-picker-state"><span>当前作品</span><b aria-hidden="true">→</b></span>';
      const cover = link.querySelector('img');
      cover.addEventListener('error', () => {
        if (scene.backdrop) cover.src = scene.backdrop;
      }, { once: true });
      cover.src = scene.cover || scene.backdrop;
      link.querySelector('strong').textContent = scene.title;
      link.querySelector('small').textContent = [scene.subject, scene.layers.length + ' 个图层'].filter(Boolean).join(' · ');
      link.addEventListener('click', event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (currentScene?.id !== scene.id) showDetail(scene);
        else window.scrollTo({ top: 0, behavior: 'instant' });
        $('#scene-title').focus({ preventScroll: true });
      });
      return link;
    });
    list.replaceChildren(...links);
  }
  for (const link of list.children) {
    if (link.dataset.sceneId === currentScene?.id) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}

function renderGallery() {
  renderWorkPicker();
  if (!galleryGrid) return;
  galleryGrid.innerHTML = '';

  const runningJobs = recentJobs.filter(
    (j) =>
      j.status === 'running' ||
      j.status === 'draft_generating' ||
      j.status === 'awaiting_approval'
  );
  const totalCount = availableScenes.length;
  galleryCount.textContent =
    runningJobs.length > 0
      ? `共 ${totalCount} 件作品 · ${runningJobs.length} 个进行中`
      : `共 ${totalCount} 件作品`;

  // In-progress or awaiting-approval jobs first
  runningJobs.forEach((job) => {
    const cardBtn = document.createElement('button');
    cardBtn.type = 'button';
    cardBtn.className = 'work-card';
    const coverSrc = job.previews?.artwork || '';
    const pillText =
      job.status === 'awaiting_approval'
        ? '待确认原画'
        : job.status === 'draft_generating'
          ? '绘制原画中'
          : '生成中';
    const footAction =
      job.status === 'awaiting_approval' ? '去审阅并确认原画 ↑' : '查看实时进度 ↑';
    cardBtn.innerHTML =
      '<div class="work-cover">' +
      (coverSrc ? `<img alt="" src="${coverSrc}">` : '') +
      '<div class="work-cover-shade"></div>' +
      '<div class="work-badges">' +
      `<span class="work-pill is-live">${pillText}</span>` +
      `<span class="work-pill is-mono">${job.progress || 0}%</span>` +
      '</div></div>' +
      '<div class="work-body">' +
      '<div class="work-title-row"><h3></h3></div>' +
      '<p class="work-desc"></p>' +
      `<div class="work-foot"><span>${footAction}</span><span class="work-foot-spec"></span></div>` +
      '</div>';
    cardBtn.querySelector('h3').textContent = job.title || 'AI 生成中…';
    cardBtn.querySelector('.work-desc').textContent =
      job.prompt || 'Antigravity 正在执行原画、RGBA 分层与 60fps 视差渲染…';
    cardBtn.querySelector('.work-foot-spec').textContent = job.aspectRatio || '9:16';
    cardBtn.addEventListener('click', () => {
      activeJobId = job.id;
      selectedDraftVersion = null;
      lastDraftCount = 0;
      renderJobState(job);
      if (job.status === 'running' || job.status === 'draft_generating') {
        startPolling(job.id);
      }
      showHome('studio', true);
    });
    galleryGrid.append(cardBtn);
  });

  // Completed artworks
  availableScenes.forEach((raw) => {
    const sc = normalizeScene(raw);
    const cardBtn = document.createElement('button');
    cardBtn.type = 'button';
    cardBtn.className = 'work-card';
    cardBtn.innerHTML =
      '<div class="work-cover">' +
      '<img alt="">' +
      '<div class="work-cover-shade"></div>' +
      '<div class="work-badges">' +
      '<span class="work-pill work-subject"></span>' +
      '<span class="work-pill is-mono work-layers"></span>' +
      '</div></div>' +
      '<div class="work-body">' +
      '<div class="work-title-row"><h3></h3><span class="work-sub" lang="en"></span></div>' +
      '<p class="work-desc"></p>' +
      '<div class="work-foot"><span>进入 3D 视差预览 →</span><span class="work-foot-spec"></span></div>' +
      '</div>';
    const img = cardBtn.querySelector('img');
    img.src = sc.cover || sc.backdrop;
    img.onerror = () => {
      if (sc.backdrop && img.src !== sc.backdrop) img.src = sc.backdrop;
    };
    cardBtn.querySelector('.work-subject').textContent = sc.subject || '精选场景';
    cardBtn.querySelector('.work-layers').textContent = `${sc.layers.length} LAYERS`;
    cardBtn.querySelector('h3').textContent = sc.title;
    cardBtn.querySelector('.work-sub').textContent = sc.subtitle || '';
    cardBtn.querySelector('.work-desc').textContent = sc.description || '';
    cardBtn.querySelector('.work-foot-spec').textContent = `${sc.width} × ${sc.height}`;
    cardBtn.addEventListener('click', () => showDetail(sc, true));
    galleryGrid.append(cardBtn);
  });
}

/* ---------- Detail Controls & Dialogs ---------- */
updatePlaying(playing);
preference.addEventListener('change', (e) => updatePlaying(!e.matches));
$('#drift').addEventListener('click', () => updatePlaying(!playing));
$('#depth').addEventListener('input', (e) => {
  strength = Number(e.target.value);
  $('#depth-value').value = strength.toFixed(1) + '×';
  card?.setStrength(strength);
  large?.setStrength(strength);
});

const observer = new IntersectionObserver(([entry]) => {
  onScreen = entry.isIntersecting;
  card?.setActive(viewMode === 'detail' && onScreen && !immersive.open);
});
observer.observe($('#stage'));

function keyboardView(event, view) {
  if (!view) return;
  const directions = {
    ArrowLeft: [-1, 0],
    ArrowRight: [1, 0],
    ArrowUp: [0, -1],
    ArrowDown: [0, 1]
  };
  if (!directions[event.key]) return;
  event.preventDefault();
  view.aimAt(...directions[event.key]);
}
$('#stage').addEventListener('keydown', (e) => keyboardView(e, card));
$('#stage').addEventListener('blur', () => card?.release());
$('.immersive-stage').addEventListener('keydown', (e) =>
  keyboardView(e, large)
);
$('.immersive-stage').addEventListener('blur', () => large?.release());
$('#guide-open').addEventListener('click', () =>
  $('#guide-dialog').showModal()
);
$('#immersive-open').addEventListener('click', () => {
  if (!currentScene || immersive.open) return;
  immersive.showModal();
  card?.setActive(false);
  if (!large) {
    const plane = $('.immersive-plane');
    large = mountParallax(plane, currentScene, plane, { trackArtworkOnly: true });
  }
  large?.setActive(true);
  large?.setStrength(strength);
  large?.setPlaying(playing);
  visible.forEach((shown, i) => large?.setLayer(i, shown));
  $('.immersive-stage').focus();
});
immersive.addEventListener('close', () => {
  large?.release();
  large?.setActive(false);
  card?.setActive(viewMode === 'detail' && onScreen);
});
document.querySelectorAll('[data-close]').forEach((button) => {
  button.addEventListener('click', () => button.closest('dialog').close());
});

/* ---------- Antigravity AI Wallpaper Studio ---------- */
const PRESETS = {
  'cyber-sakura': {
    title: '雨夜霓虹樱',
    subject: '赛博少女',
    aspect: '9:16',
    fx: 'rain',
    prompt:
      '霓虹雨夜的东京天台，银发赛博少女撑着发光透明雨伞回眸微笑，远景是紫青色调的摩天楼与全息招牌，中景是微微发光的空中铁轨与霓虹灯牌，前景飘落几片近景发光粉青色樱花花瓣。'
  },
  'sky-island': {
    title: '云端浮空城',
    subject: '奇幻风景',
    aspect: '16:9',
    fx: 'fairy_motes',
    prompt:
      '日落金色晚霞中的浮空天空之城，远景是层叠云海与发光太阳，中景是漂浮在空中的古代白色尖塔浮岛与倾泻瀑布，近景有飞过的白鸽与金色光尘和前景悬垂绿叶。'
  },
  'deep-jellyfish': {
    title: '深海琉璃梦',
    subject: '海洋幻想',
    aspect: '9:16',
    fx: 'fairy_motes',
    prompt:
      '静谧幽蓝的深海海底神殿，远景是穿透海面的丁达尔光束与发光珊瑚山谷，中景是半透明发光青紫色巨型水母群缓缓游动，前景是近距离晶莹气泡与发光小水母。'
  },
  'snow-shrine': {
    title: '雪夜红叶庭',
    subject: '和风夜景',
    aspect: '9:16',
    fx: 'stars',
    prompt:
      '冬夜静谧的京都山间神社，远景是深蓝星空与薄雾雪山，中景是温暖灯笼照亮的朱红鸟居与石阶，前景两侧是积雪的火红枫枝与暖光灯笼框架。'
  }
};

function showMessage(text, isError = false) {
  genMessage.textContent = text;
  genMessage.classList.toggle('is-error', isError);
  genMessage.hidden = false;
}

function clearMessage() {
  genMessage.hidden = true;
}

function setBridgeState(connected, serverReachable) {
  studioConnected = connected;
  serverOnline = serverReachable;
  if (detailDeleteBtn && currentScene) {
    detailDeleteBtn.hidden = !(serverOnline && currentScene.deletable !== false && currentScene.id !== 'featured');
  }
  syncLayerEditorChrome();
  if (navBridge) {
    navBridge.hidden = !serverReachable;
    navBridge.classList.toggle('is-offline', !connected);
    navBridgeText.textContent = connected
      ? 'Antigravity 已连接'
      : '未连接 Antigravity';
  }
  studioBridge.classList.toggle('is-connected', connected);
  studioBridge.classList.toggle('is-offline', !connected);
  if (connected) {
    studioBridgeText.textContent = 'Antigravity 模型已就绪';
    offlineBanner.hidden = true;
  } else if (serverReachable) {
    studioBridgeText.textContent = '本地服务在线 · 未绑定 Antigravity';
    offlineBanner.hidden = false;
  } else {
    studioBridgeText.textContent = '静态离线模式';
    offlineBanner.hidden = false;
  }
  syncSubmitState();
}

function openLightbox(src) {
  if (!src || !imageLightbox || !lightboxImg) return;
  lightboxImg.src = src;
  imageLightbox.showModal();
}

imageLightbox?.addEventListener('click', (e) => {
  if (e.target === imageLightbox) imageLightbox.close();
});
draftZoomBtn?.addEventListener('click', () => {
  if (draftPreviewImg?.src) openLightbox(draftPreviewImg.src);
});
$('#preview-artwork-img')?.addEventListener('click', () => {
  const src = $('#preview-artwork-img')?.src;
  if (src) openLightbox(src);
});
$('#preview-qa-img')?.addEventListener('click', () => {
  const src = $('#preview-qa-img')?.src;
  if (src) openLightbox(src);
});

function renderDraftReview(job) {
  const drafts = job.drafts || [];
  const inDraftPhase = job.phase === 'draft' && drafts.length > 0;
  draftReviewBox.hidden = !inDraftPhase;
  if (!inDraftPhase) return;

  // Automatically switch to newest draft when a new revision arrives
  if (drafts.length > lastDraftCount || !drafts.some((d) => d.version === selectedDraftVersion)) {
    selectedDraftVersion = drafts[drafts.length - 1].version;
    lastDraftCount = drafts.length;
  }

  const chosen = drafts.find((d) => d.version === selectedDraftVersion) || drafts[drafts.length - 1];
  selectedDraftVersion = chosen.version;

  draftVersionsEl.innerHTML = '';
  drafts.forEach((d) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'draft-ver-btn';
    btn.role = 'tab';
    btn.textContent = `v${d.version}`;
    btn.setAttribute('aria-selected', String(d.version === chosen.version));
    btn.addEventListener('click', () => {
      selectedDraftVersion = d.version;
      renderDraftReview(job);
    });
    draftVersionsEl.append(btn);
  });

  if (draftPreviewImg.dataset.src !== chosen.url) {
    draftPreviewImg.dataset.src = chosen.url;
    draftPreviewImg.src = chosen.url;
  }

  if (chosen.feedback) {
    draftNoteEl.textContent = `v${chosen.version} 说明：${chosen.feedback}`;
    draftNoteEl.hidden = false;
  } else {
    draftNoteEl.hidden = true;
  }

  const busy = job.status === 'draft_generating';
  draftApproveBtn.disabled = busy || !studioConnected;
  draftReviseBtn.disabled = busy || !studioConnected;
  draftFeedbackInput.disabled = busy;
  draftApproveText.textContent = busy
    ? `正在绘制 v${job.expectedDraftVersion}…`
    : `满意 v${chosen.version}，开始生成 2.5D 壁纸`;
  draftReviseText.textContent = busy
    ? `正在按意见重绘 v${job.expectedDraftVersion}…`
    : '按意见重新生成原画';
}

function setMonitorProgress(value, running = false, isError = false) {
  const fill = $('#monitor-progress');
  const percent = Math.max(0, Math.min(100, Number(value) || 0));
  fill.style.width = `${percent}%`;
  fill.classList.toggle('is-running', running && !isError);
  fill.classList.toggle('is-error', isError);
  fill.parentElement.setAttribute('aria-valuenow', String(percent));
}

function eventLabelMeta(eventName) {
  switch (eventName) {
    case 'started':
      return { text: '开始', cls: 'is-live' };
    case 'progress':
      return { text: '进度', cls: 'is-live' };
    case 'draft_ready':
      return { text: '底图就绪', cls: 'is-ok' };
    case 'completed':
      return { text: '完成', cls: 'is-ok' };
    case 'failed':
      return { text: '失败', cls: 'is-error' };
    case 'cancelled':
      return { text: '已取消', cls: 'is-error' };
    default:
      return { text: eventName || '状态', cls: '' };
  }
}

function renderJobEvents(job) {
  if (!monitorEvents || !monitorEventsList || !monitorEventsCount) return;
  const events = Array.isArray(job.events) ? job.events : [];
  monitorEvents.hidden = events.length === 0;
  if (events.length === 0) return;
  monitorEventsCount.textContent = `${events.length} 条`;
  monitorEventsList.innerHTML = '';
  events
    .slice()
    .reverse()
    .slice(0, 10)
    .forEach((ev) => {
      const li = document.createElement('li');
      const timeStr = (ev.localTime || '').split(' ').pop() || '--:--:--';
      const tag = eventLabelMeta(ev.event);
      li.innerHTML =
        '<span class="event-time"></span>' +
        `<span class="event-tag ${tag.cls}"></span>` +
        '<span class="event-msg"></span>';
      li.querySelector('.event-time').textContent = timeStr;
      li.querySelector('.event-tag').textContent = tag.text;
      li.querySelector('.event-msg').textContent =
        ev.message || ev.code || ev.stage || ev.event;
      monitorEventsList.append(li);
    });
}

function renderJobErrorPanel(job) {
  if (!monitorError) return;
  const hasError =
    (job.status === 'failed' || job.status === 'incomplete') && Boolean(job.error);
  monitorError.hidden = !hasError;
  if (!hasError) return;

  const err = job.error;
  monitorErrorTitle.textContent = err.title || '生成失败';
  if (err.code) {
    monitorErrorCode.textContent = err.code;
    monitorErrorCode.hidden = false;
  } else {
    monitorErrorCode.hidden = true;
  }
  if (err.retryAfter) {
    monitorErrorTimer.textContent = `预计 ${err.retryAfter} 后重置`;
    monitorErrorTimer.hidden = false;
  } else {
    monitorErrorTimer.hidden = true;
  }
  monitorErrorMsg.textContent = err.message || 'Antigravity 执行未能完成。';

  const tips = Array.isArray(err.suggestions) ? err.suggestions.filter(Boolean) : [];
  monitorErrorTips.innerHTML = '';
  monitorErrorTips.hidden = tips.length === 0;
  tips.forEach((tip) => {
    const li = document.createElement('li');
    li.textContent = tip;
    monitorErrorTips.append(li);
  });

  if (err.detail && err.detail !== err.message) {
    monitorErrorDetail.textContent = err.detail;
    monitorErrorDetailWrap.hidden = false;
  } else {
    monitorErrorDetailWrap.hidden = true;
  }

  if (monitorRetryBtn) {
    monitorRetryBtn.hidden = !job.canRetry;
    monitorRetryBtn.disabled = !studioConnected;
    monitorRetryText.textContent = '重试当前步骤';
  }
  if (monitorUploadDraftBtn) {
    monitorUploadDraftBtn.hidden = !job.canUploadDraft;
    monitorUploadDraftBtn.disabled = !serverOnline;
    monitorUploadDraftText.textContent = '改用本地图片继续';
  }
}

function renderJobState(job) {
  if (!job) return;
  activeJob = job;
  const isRunning = job.status === 'running' || job.status === 'draft_generating';
  const isError = job.status === 'failed';
  $('#monitor-title').textContent = job.title || 'AI 视差壁纸';
  setMonitorProgress(job.progress, isRunning, isError);

  const badge = $('#monitor-badge');
  badge.classList.remove('is-running', 'is-done', 'is-warn', 'is-error');
  if (job.status === 'completed') {
    badge.textContent = '已完成 100%';
    badge.classList.add('is-done');
    lastCompletedScene = job.scene || lastCompletedScene;
  } else if (job.status === 'awaiting_approval') {
    badge.textContent = `待确认原画 (v${job.expectedDraftVersion})`;
    badge.classList.add('is-warn');
  } else if (job.status === 'draft_generating') {
    badge.textContent = `原画绘制中 (v${job.expectedDraftVersion})`;
    badge.classList.add('is-running');
  } else if (job.status === 'running') {
    badge.textContent = job.waitingSubagents
      ? `生图拆层中 ${job.progress || 0}%`
      : `生成中 ${job.progress || 0}%`;
    badge.classList.add('is-running');
  } else if (job.status === 'failed') {
    badge.textContent =
      job.error?.code === 'QUOTA_EXHAUSTED' ? '配额耗尽 · 失败' : '生成失败';
    badge.classList.add('is-error');
  } else {
    badge.textContent = job.status === 'cancelled' ? '已取消' : '已暂停 / 未完成';
    badge.classList.add('is-warn');
  }

  // Live agent feedback banner while actively running
  if (monitorLiveNote && monitorLiveNoteText) {
    const liveMsg = isRunning ? job.feedback?.message || '' : '';
    monitorLiveNote.hidden = !liveMsg;
    if (liveMsg) monitorLiveNoteText.textContent = liveMsg;
  }

  renderJobErrorPanel(job);

  const list = $('#pipeline-steps');
  list.innerHTML = '';
  (job.stages || []).forEach((stage) => {
    const li = document.createElement('li');
    if (stage.done) li.classList.add('is-done');
    else if (job.activeStage === stage.key && isError) li.classList.add('is-error');
    else if (job.activeStage === stage.key && isRunning) li.classList.add('is-active');
    li.innerHTML = '<span class="step-dot"></span><span></span>';
    li.querySelector('span:last-child').textContent = stage.label;
    list.append(li);
  });

  renderDraftReview(job);

  // In Phase 2 (or completed), show compact artwork + QA previews
  const showCompactPreviews = job.phase !== 'draft';
  const previews = job.previews || {};
  const hasArt = showCompactPreviews && Boolean(previews.artwork);
  const hasQa = showCompactPreviews && Boolean(previews.layersQa);
  $('#monitor-previews').hidden = !(hasArt || hasQa);
  $('#preview-artwork-box').hidden = !hasArt;
  if (hasArt && $('#preview-artwork-img').dataset.src !== previews.artwork) {
    $('#preview-artwork-img').dataset.src = previews.artwork;
    $('#preview-artwork-img').src = previews.artwork;
  }
  $('#preview-qa-box').hidden = !hasQa;
  if (hasQa && $('#preview-qa-img').dataset.src !== previews.layersQa) {
    $('#preview-qa-img').dataset.src = previews.layersQa;
    $('#preview-qa-img').src = previews.layersQa;
  }

  $('#monitor-done').hidden = job.status !== 'completed';
  if (job.status === 'completed' && monitorDoneText) {
    monitorDoneText.textContent =
      job.feedback?.message || '新壁纸已制作完成并加入作品库！';
  }
  renderJobEvents(job);

  const hasConv = Boolean(job.conversationId);
  const canDeleteJob = serverOnline && job.deletable !== false && Boolean(job.id);
  if (monitorConvWrap) monitorConvWrap.hidden = !hasConv;
  if (hasConv) $('#monitor-conv-id').textContent = job.conversationId;
  if (monitorDeleteBtn) {
    monitorDeleteBtn.hidden = !canDeleteJob;
    if (monitorDeleteText) {
      monitorDeleteText.textContent =
        job.phase === 'draft'
          ? '删除此草稿'
          : job.status === 'completed'
            ? '删除此作品'
            : '删除此任务';
    }
  }
  $('#monitor-meta').hidden = !(hasConv || canDeleteJob);
}

function resetMonitorIdle() {
  activeJob = null;
  activeJobId = null;
  selectedDraftVersion = null;
  lastDraftCount = 0;
  $('#monitor-title').textContent = '等待生成任务';
  setMonitorProgress(0, false, false);
  const badge = $('#monitor-badge');
  badge.classList.remove('is-running', 'is-done', 'is-warn', 'is-error');
  badge.textContent = '空闲';
  if (monitorLiveNote) monitorLiveNote.hidden = true;
  if (monitorError) monitorError.hidden = true;
  if (monitorEvents) monitorEvents.hidden = true;
  draftReviewBox.hidden = true;
  $('#monitor-previews').hidden = true;
  $('#monitor-done').hidden = true;
  $('#monitor-meta').hidden = true;
  const list = $('#pipeline-steps');
  list.innerHTML =
    '<li><span class="step-dot"></span><span>原画底图生成与人工确认</span></li>' +
    '<li><span class="step-dot"></span><span>景深分层设计</span></li>' +
    '<li><span class="step-dot"></span><span>Nano Banana 3 并行 RGBA 拆层</span></li>' +
    '<li><span class="step-dot"></span><span>Alpha 透明通道校验</span></li>' +
    '<li><span class="step-dot"></span><span>60fps 2.5D 视差渲染</span></li>' +
    '<li><span class="step-dot"></span><span>壁纸站点与全平台包导出</span></li>';
}

function askDelete({ id, title, kind, fromDetail = false }) {
  if (!id || !confirmDeleteDialog) return;
  pendingDeleteTarget = { id, title, kind, fromDetail };
  confirmDeleteTitle.textContent =
    kind === 'draft' ? '确认删除待确认草稿？' : '确认删除此作品？';
  confirmDeleteTarget.textContent = `「${title || id}」`;
  confirmDeleteWarn.textContent =
    kind === 'draft'
      ? '删除后将永久移除该草稿的所有版本原画与任务记录，此操作无法撤销。'
      : '删除后将永久移除本地任务目录中的原画草稿、RGBA 图层、渲染视频及全平台壁纸包，此操作无法撤销。';
  confirmDeleteOk.disabled = false;
  confirmDeleteOkText.textContent = '确认永久删除';
  confirmDeleteDialog.showModal();
  confirmDeleteCancel?.focus();
}

detailDeleteBtn?.addEventListener('click', () => {
  if (!currentScene || !currentScene.id || currentScene.id === 'featured') return;
  askDelete({
    id: currentScene.id,
    title: currentScene.title,
    kind: 'work',
    fromDetail: true
  });
});

monitorDeleteBtn?.addEventListener('click', () => {
  if (!activeJob) return;
  askDelete({
    id: activeJob.id,
    title: activeJob.title,
    kind: activeJob.phase === 'draft' ? 'draft' : 'work',
    fromDetail: false
  });
});

confirmDeleteOk?.addEventListener('click', async () => {
  if (!pendingDeleteTarget) return;
  const { id, title, fromDetail } = pendingDeleteTarget;
  confirmDeleteOk.disabled = true;
  confirmDeleteOkText.textContent = '正在删除…';
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(id)}`, {
      method: 'DELETE'
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    confirmDeleteDialog.close();
    pendingDeleteTarget = null;

    if (activeJobId === id) {
      stopPolling();
      resetMonitorIdle();
    }
    if (lastCompletedScene?.id === id) {
      lastCompletedScene = null;
    }

    availableScenes = (data.scenes || []).map(normalizeScene);
    if (availableScenes.length === 0 && window.parallaxScene) {
      availableScenes = [normalizeScene(window.parallaxScene)];
    }
    recentJobs = data.jobs || [];
    renderGallery();
    renderHistory(recentJobs);

    if (!activeJob && recentJobs.length > 0) {
      const nextJob =
        recentJobs.find((j) => j.status === 'awaiting_approval') ||
        recentJobs.find((j) => j.status === 'draft_generating' || j.status === 'running') ||
        recentJobs[0];
      if (nextJob) {
        activeJobId = nextJob.id;
        renderJobState(nextJob);
        if (nextJob.status === 'running' || nextJob.status === 'draft_generating') {
          startPolling(nextJob.id);
        }
      }
    }

    if (fromDetail) {
      showHome('gallery', true);
    }
    showMessage(`已永久删除「${title || id}」。`);
  } catch (err) {
    confirmDeleteDialog.close();
    pendingDeleteTarget = null;
    showMessage(`删除失败：${err.message}`, true);
  } finally {
    confirmDeleteOk.disabled = false;
    confirmDeleteOkText.textContent = '确认永久删除';
  }
});

monitorOpenWork?.addEventListener('click', () => {
  if (lastCompletedScene) showDetail(lastCompletedScene, true);
});

draftReviseBtn?.addEventListener('click', async () => {
  if (!activeJob) return;
  const feedback = draftFeedbackInput.value.trim();
  if (!feedback) {
    showMessage('请先在右侧输入框填写希望修改的地方，例如人物姿势、配色或背景元素。', true);
    draftFeedbackInput.focus();
    return;
  }
  clearMessage();
  draftReviseBtn.disabled = true;
  draftApproveBtn.disabled = true;
  draftReviseText.textContent = '正在发送修改要求…';
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(activeJob.id)}/revise`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        feedback,
        baseVersion: selectedDraftVersion
      })
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || `HTTP ${res.status}`);
    draftFeedbackInput.value = '';
    showMessage(`已发送修改要求，Antigravity 正在基于 v${selectedDraftVersion} 重绘新版原画…`);
    renderJobState(data.job);
    startPolling(data.job.id);
  } catch (err) {
    showMessage(`修改请求失败：${err.message}`, true);
    renderDraftReview(activeJob);
  }
});

draftApproveBtn?.addEventListener('click', async () => {
  if (!activeJob || submitting || draftApproveBtn.disabled) return;
  clearMessage();
  draftApproveBtn.disabled = true;
  draftReviseBtn.disabled = true;
  draftApproveText.textContent = '正在启动 2.5D 拆层与渲染…';
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(activeJob.id)}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        version: selectedDraftVersion,
        title: genTitle.value.trim(),
        subject: genSubject.value.trim(),
        fx: genFx.value
      })
    });
    const data = await res.json();
    if (!res.ok || !data.ok) throw new Error(data.error || `HTTP ${res.status}`);
    showMessage(`已确认原画 v${selectedDraftVersion}！Antigravity 开始并行 RGBA 拆层与 60fps 2.5D 渲染…`);
    renderJobState(data.job);
    startPolling(data.job.id);
    refreshStatus(false);
  } catch (err) {
    showMessage(`启动 2.5D 生成失败：${err.message}`, true);
    renderDraftReview(activeJob);
  }
});

monitorRetryBtn?.addEventListener('click', async () => {
  if (!activeJob || monitorRetryBtn.disabled) return;
  clearMessage();
  monitorRetryBtn.disabled = true;
  monitorRetryText.textContent = '正在重新派发…';
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(activeJob.id)}/retry`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}'
    });
    const data = await res.json();
    if (!res.ok || !data.ok || !data.job) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    notifiedStates.delete(data.job.id);
    showMessage(`已重新派发任务「${data.job.title}」，Antigravity 正在重试…`);
    applyJobUpdate(data.job, { notify: false });
    startPolling(data.job.id);
  } catch (err) {
    showMessage(`重试失败：${err.message}`, true);
    renderJobState(activeJob);
  }
});

monitorUploadDraftBtn?.addEventListener('click', () => {
  if (!activeJob || monitorUploadDraftBtn.disabled) return;
  monitorUploadDraftFile?.click();
});

monitorUploadDraftFile?.addEventListener('change', () => {
  const file = monitorUploadDraftFile.files?.[0];
  monitorUploadDraftFile.value = '';
  if (!file || !activeJob) return;
  if (!/^image\/(png|jpeg|webp)$/i.test(file.type)) {
    showMessage('仅支持 PNG、JPG 或 WebP 图片。', true);
    return;
  }
  if (file.size > 15 * 1024 * 1024) {
    showMessage('图片大小请控制在 15 MB 以内。', true);
    return;
  }
  const jobId = activeJob.id;
  monitorUploadDraftBtn.disabled = true;
  monitorUploadDraftText.textContent = '正在上传原图…';
  const reader = new FileReader();
  reader.onload = async () => {
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}/upload-draft`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ imageDataUrl: String(reader.result || '') })
      });
      const data = await res.json();
      if (!res.ok || !data.ok || !data.job) {
        throw new Error(data.error || `HTTP ${res.status}`);
      }
      notifiedStates.delete(data.job.id);
      selectedDraftVersion = null;
      lastDraftCount = 0;
      applyJobUpdate(data.job, { notify: false });
      showMessage(`已上传本地原图作为 v${data.job.expectedDraftVersion}，现在可直接点击「开始生成 2.5D 壁纸」。`);
    } catch (err) {
      showMessage(`上传本地原图失败：${err.message}`, true);
      if (activeJob) renderJobState(activeJob);
    }
  };
  reader.onerror = () => {
    showMessage('读取本地图片失败，请重新选择文件。', true);
    if (activeJob) renderJobState(activeJob);
  };
  reader.readAsDataURL(file);
});

function renderHistory(jobs) {
  const box = $('#history-box');
  const list = $('#history-list');
  if (!jobs || jobs.length === 0) {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  list.innerHTML = '';
  jobs.slice(0, 6).forEach((job) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'history-item';
    let stateLabel = '未完成';
    let stateCls = '';
    if (job.status === 'completed') {
      stateLabel = '已完成 · 点击预览';
      stateCls = 'is-done';
    } else if (job.status === 'awaiting_approval') {
      stateLabel = '待确认原画';
    } else if (job.status === 'draft_generating') {
      stateLabel = '绘制原画中';
      stateCls = 'is-running';
    } else if (job.status === 'running') {
      stateLabel = `生成中 ${job.progress}%`;
      stateCls = 'is-running';
    } else if (job.status === 'failed') {
      stateLabel = job.error?.code === 'QUOTA_EXHAUSTED' ? '配额耗尽 · 失败' : '生成失败';
      stateCls = 'is-error';
    } else if (job.status === 'cancelled') {
      stateLabel = '已取消';
    }
    btn.innerHTML =
      '<span class="history-item-title"></span><span class="history-item-state"></span>';
    btn.querySelector('.history-item-title').textContent = job.title || job.id;
    const stateEl = btn.querySelector('.history-item-state');
    stateEl.textContent = stateLabel;
    if (stateCls) stateEl.classList.add(stateCls);
    btn.addEventListener('click', () => {
      activeJobId = job.id;
      selectedDraftVersion = null;
      lastDraftCount = 0;
      renderJobState(job);
      if (job.scene) {
        showDetail(job.scene, true);
      } else if (job.status === 'running' || job.status === 'draft_generating') {
        startPolling(job.id);
      }
    });
    list.append(btn);
  });
}

async function applyJobUpdate(job, { notify = true } = {}) {
  if (!job || !job.id) return;
  const idx = recentJobs.findIndex((j) => j.id === job.id);
  if (idx >= 0) recentJobs[idx] = job;
  else recentJobs.unshift(job);
  renderGallery();
  renderHistory(recentJobs);

  if (activeJobId && activeJobId !== job.id) return;
  activeJobId = job.id;
  renderJobState(job);

  const stateKey = `${job.status}:${job.attempt || 1}:${job.expectedDraftVersion || 1}:${job.error?.code || ''}`;
  const isNewNotification = notifiedStates.get(job.id) !== stateKey;

  if (job.status === 'awaiting_approval') {
    stopPolling();
    if (notify && isNewNotification) {
      notifiedStates.set(job.id, stateKey);
      showMessage(
        job.feedback?.message ||
          `原画底图 v${job.expectedDraftVersion} 已生成！请先在右侧审阅，满意即可点击「开始生成 2.5D 壁纸」，或直接输入修改意见。`
      );
    }
  } else if (job.status === 'completed') {
    stopPolling();
    await refreshStatus(false);
    if (job.scene) {
      lastCompletedScene = job.scene;
    }
    if (notify && isNewNotification) {
      notifiedStates.set(job.id, stateKey);
      showMessage(
        job.scene
          ? `「${job.scene.title}」已生成完毕并加入作品库！点击右侧「进入 3D 视差预览」或下方卡片即可体验。`
          : job.feedback?.message || '壁纸已生成完毕！'
      );
    }
  } else if (job.status === 'failed' || job.status === 'incomplete' || job.status === 'cancelled') {
    stopPolling();
    if (notify && isNewNotification) {
      notifiedStates.set(job.id, stateKey);
      const errMsg =
        job.error?.message ||
        (job.status === 'cancelled' ? '任务已取消。' : '生成任务未能完成，请查看右侧详情或点击重试。');
      showMessage(`任务「${job.title || job.id}」${job.status === 'failed' ? '生成失败' : '已中止'}：${errMsg}`, true);
    }
  }
}

async function pollJobOnce(jobId) {
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, {
      cache: 'no-store'
    });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.ok || !data.job || activeJobId !== jobId || submitting) return;
    await applyJobUpdate(data.job, { notify: true });
  } catch (_) {
    // Keep polling softly on transient errors
  }
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function startPolling(jobId) {
  stopPolling();
  activeJobId = jobId;
  pollJobOnce(jobId);
  const intervalMs = sseConnected ? 8000 : 3000;
  pollTimer = setInterval(() => pollJobOnce(jobId), intervalMs);
}

function connectEventStream() {
  if (location.protocol === 'file:' || typeof EventSource === 'undefined' || eventSource) return;
  try {
    const es = new EventSource('/api/events');
    eventSource = es;
    es.addEventListener('ready', () => {
      sseConnected = true;
    });
    es.addEventListener('job_update', (ev) => {
      try {
        const data = JSON.parse(ev.data || '{}');
        if (data.job && !submitting) {
          applyJobUpdate(data.job, { notify: true });
        }
      } catch (_) {
        // Ignore malformed SSE frames
      }
    });
    es.addEventListener('job_deleted', () => {
      refreshStatus(false);
    });
    es.onerror = () => {
      sseConnected = false;
    };
  } catch (_) {
    sseConnected = false;
  }
}

function getStaticScenes() {
  if (Array.isArray(window.parallaxGallery) && window.parallaxGallery.length > 0) {
    return window.parallaxGallery.map(normalizeScene);
  }
  return window.parallaxScene ? [normalizeScene(window.parallaxScene)] : [];
}

async function refreshStatus(autoAttachRunning = true) {
  if (location.protocol === 'file:') {
    setBridgeState(false, false);
    availableScenes = getStaticScenes();
    renderGallery();
    syncRouteFromHash();
    return;
  }
  try {
    const res = await fetch('/api/status', { cache: 'no-store' });
    if (!res.ok) throw new Error('status not ok');
    const data = await res.json();
    setBridgeState(Boolean(data.connected), true);
    connectEventStream();
    availableScenes = (data.scenes || []).map(normalizeScene);
    if (availableScenes.length === 0) {
      availableScenes = getStaticScenes();
    }
    recentJobs = data.jobs || [];
    renderGallery();
    renderHistory(recentJobs);
    if (autoAttachRunning && !activeJobId && recentJobs.length > 0) {
      const priority =
        recentJobs.find((j) => j.status === 'awaiting_approval') ||
        recentJobs.find((j) => j.status === 'draft_generating' || j.status === 'running') ||
        recentJobs[0];
      if (priority) {
        activeJobId = priority.id;
        renderJobState(priority);
        if (priority.status === 'running' || priority.status === 'draft_generating') {
          startPolling(priority.id);
        }
      }
    }
    syncRouteFromHash();
  } catch (_) {
    setBridgeState(false, false);
    availableScenes = getStaticScenes();
    renderGallery();
    syncRouteFromHash();
  }
}

// Presets
$('#preset-row')?.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-preset]');
  if (!btn) return;
  const preset = PRESETS[btn.dataset.preset];
  if (!preset) return;
  genPrompt.value = preset.prompt;
  genTitle.value = preset.title;
  genSubject.value = preset.subject;
  genAspect.value = preset.aspect;
  genFx.value = preset.fx;
  clearMessage();
});

// Upload reference image
function handleImageFile(file) {
  if (!file || submitting) return;
  if (!/^image\/(png|jpeg|webp)$/i.test(file.type)) {
    showMessage('仅支持 PNG、JPG 或 WebP 图片。', true);
    return;
  }
  if (file.size > 15 * 1024 * 1024) {
    showMessage('图片大小请控制在 15 MB 以内。', true);
    return;
  }
  const reader = new FileReader();
  const version = ++imageReadVersion;
  readingImage = true;
  syncSubmitState();
  reader.onload = () => {
    if (version !== imageReadVersion) return;
    readingImage = false;
    uploadedDataUrl = String(reader.result || '');
    uploadThumb.src = uploadedDataUrl;
    uploadName.textContent = file.name;
    uploadEmpty.hidden = true;
    uploadPreview.hidden = false;
    syncSubmitState();
    clearMessage();
  };
  reader.onerror = () => {
    if (version !== imageReadVersion) return;
    clearUpload();
    showMessage('读取图片失败，请重新选择文件。', true);
  };
  reader.readAsDataURL(file);
}

uploadZone?.addEventListener('click', (e) => {
  if (submitting || e.target === genFile || e.target.closest('#upload-clear')) return;
  genFile.click();
});
genFile?.addEventListener('change', () => handleImageFile(genFile.files?.[0]));
uploadZone?.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadZone.classList.add('is-dragover');
});
uploadZone?.addEventListener('dragleave', () => {
  uploadZone.classList.remove('is-dragover');
});
uploadZone?.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadZone.classList.remove('is-dragover');
  handleImageFile(e.dataTransfer?.files?.[0]);
});
function clearUpload() {
  ++imageReadVersion;
  readingImage = false;
  uploadedDataUrl = null;
  genFile.value = '';
  uploadThumb.removeAttribute('src');
  uploadPreview.hidden = true;
  uploadEmpty.hidden = false;
  syncSubmitState();
}
uploadClear?.addEventListener('click', () => {
  if (!submitting) clearUpload();
});

// Copy prompt helper
genCopy?.addEventListener('click', async () => {
  const desc = genPrompt.value.trim() || '（请填写壁纸描述）';
  const text =
    `请用 banana3-25d-parallax 为我生成一套完整的 2.5D 视差壁纸并导出到 Parallax Lab：\n` +
    `- 画面描述：${desc}\n` +
    `- 画面比例：${genAspect.value}\n` +
    `- 氛围特效：${genFx.value}` +
    (genTitle.value.trim() ? `\n- 标题：${genTitle.value.trim()}` : '');
  try {
    await navigator.clipboard.writeText(text);
    showMessage('已复制生成指令，可直接粘贴发送给 Antigravity。');
  } catch (_) {
    showMessage('浏览器不允许自动复制，请手动复制输入框内容。', true);
  }
});

// Track the submission, rather than deduplicating by artwork. The same artwork
// may legitimately be used for another project after this submission succeeds.
const retryStorageKey = 'parallax.pendingSubmission.v1';
async function submissionFor(payload) {
  const body = JSON.stringify(payload);
  if (pendingSubmission?.body === body) return pendingSubmission;
  let fingerprint = '';
  let saved;
  if (globalThis.crypto?.subtle) {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(body));
    fingerprint = Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('');
    try { saved = JSON.parse(sessionStorage.getItem(retryStorageKey)); } catch (_) {}
  }
  const key = globalThis.crypto?.randomUUID?.() ||
    Array.from(crypto.getRandomValues(new Uint8Array(18)), n => n.toString(16).padStart(2, '0')).join('');
  pendingSubmission = { body, fingerprint, key, jobId: null };
  if (fingerprint && saved?.fingerprint === fingerprint) {
    pendingSubmission.key = saved.key;
    pendingSubmission.jobId = saved.jobId;
  }
  rememberSubmission();
  return pendingSubmission;
}

function rememberSubmission() {
  try {
    if (!pendingSubmission) { sessionStorage.removeItem(retryStorageKey); return; }
    const {fingerprint, key, jobId} = pendingSubmission;
    if (fingerprint) sessionStorage.setItem(retryStorageKey, JSON.stringify({fingerprint, key, jobId}));
  } catch (_) { /* In-memory retries still work when storage is unavailable. */ }
}

async function requestJob(url, payload) {
  const res = await fetch(url, payload === undefined ? {cache: 'no-store'} : {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)
  });
  const data = await res.json();
  if (!res.ok || !data.ok || !data.job) throw new Error(data.error || `HTTP ${res.status}`);
  return data.job;
}

genForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (submitting || readingImage) return;
  clearMessage();
  if (!studioConnected) {
    showMessage('请先通过 Antigravity 启动 studio_server.py 后再提交生成任务。', true);
    return;
  }
  const payload = {
    prompt: genPrompt.value.trim(), title: genTitle.value.trim(), subject: genSubject.value.trim(),
    aspectRatio: genAspect.value, fx: genFx.value, model: genModel.value, imageDataUrl: uploadedDataUrl
  };
  if (!payload.prompt && !payload.imageDataUrl) {
    showMessage('请先填写壁纸创意描述，或上传一张原图。', true);
    genPrompt.focus();
    return;
  }

  submitting = true;
  syncSubmitState();
  try {
    const attempt = await submissionFor(payload);
    let job = attempt.jobId
      ? await requestJob(`/api/jobs/${encodeURIComponent(attempt.jobId)}`)
      : await requestJob('/api/generate', {...payload, submissionId: attempt.key});
    attempt.jobId = job.id;
    rememberSubmission();
    // Older running bridges stage uploaded artwork first. Continue that exact
    // job automatically even when the first production request needs a retry.
    if (payload.imageDataUrl && job.status === 'awaiting_approval') {
      job = await requestJob(`/api/jobs/${encodeURIComponent(job.id)}/approve`, {version: 1});
    }
    pendingSubmission = null;
    rememberSubmission();
    if (payload.imageDataUrl) clearUpload();
    if (genPrompt.value.trim() === payload.prompt) genPrompt.value = '';
    selectedDraftVersion = null;
    lastDraftCount = 0;
    renderJobState(job);
    showMessage(payload.imageDataUrl ? '已采用上传原图，开始制作 2.5D 壁纸。'
      : '已提交原画绘制，完成后可在任务面板确认或修改。');
    startPolling(job.id);
    refreshStatus(false);
  } catch (err) {
    showMessage(`提交未完成：${err.message}。可以重试本次提交。`, true);
  } finally {
    submitting = false;
    syncSubmitState();
  }
});

// Boot with built-in published gallery immediately, then sync live server
availableScenes = getStaticScenes();
if (availableScenes.length > 0) {
  renderGallery();
}
refreshStatus(true);
