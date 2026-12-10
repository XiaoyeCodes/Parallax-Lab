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
  arrowLeft: '<path d="M19 12H5m6 6-6-6 6-6"/>'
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
const immersive = $('#immersive');

/* ---------- App State ---------- */
const preference = matchMedia('(prefers-reduced-motion: reduce)');
let viewMode = 'home'; // 'home' | 'detail'
let currentScene = null;
let card = null;
let large = null;
let visible = [];
let playing = !preference.matches;
let strength = 1;
let onScreen = true;

let studioConnected = false;
let availableScenes = [];
let recentJobs = [];
let activeJobId = null;
let lastCompletedScene = null;
let pollTimer = null;
let uploadedDataUrl = null;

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
  const grid = $('#layer-grid');
  grid.innerHTML = '';
  scene.layers.forEach((layer, i) => {
    const button = document.createElement('button');
    button.className = 'layer-card';
    button.type = 'button';
    button.setAttribute('aria-pressed', 'true');
    button.setAttribute('aria-label', layer.label);
    button.innerHTML =
      '<div class="layer-art"><img alt=""><span class="layer-id"></span><span class="eye"></span></div><div class="layer-details"><strong></strong><span class="layer-depth"></span></div>';
    button.querySelector('img').src = layer.thumb;
    button.querySelector('strong').textContent = layer.label;
    button.querySelector('.layer-id').textContent =
      'L' + String(i + 1).padStart(2, '0');
    button.querySelector('.eye').innerHTML = icon('eye');
    button.querySelector('.layer-depth').textContent = 'Z ' + layer.z;
    button.addEventListener('click', () => {
      visible[i] = !visible[i];
      card?.setLayer(i, visible[i]);
      large?.setLayer(i, visible[i]);
      button.setAttribute('aria-pressed', String(visible[i]));
      button.querySelector('.eye').innerHTML = icon(
        visible[i] ? 'eye' : 'off'
      );
      updateCount();
    });
    grid.append(button);
  });
  updateCount();
}

/* ---------- View Routing (Home vs Artwork Detail) ---------- */
function showHome(scrollTarget = null, updateHash = true) {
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
      showDetail(found, false);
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
function renderGallery() {
  if (!galleryGrid) return;
  galleryGrid.innerHTML = '';

  const runningJobs = recentJobs.filter((j) => j.status === 'running');
  const totalCount = availableScenes.length;
  galleryCount.textContent =
    runningJobs.length > 0
      ? `共 ${totalCount} 件作品 · ${runningJobs.length} 个生成中`
      : `共 ${totalCount} 件作品`;

  // In-progress generation cards first
  runningJobs.forEach((job) => {
    const cardBtn = document.createElement('button');
    cardBtn.type = 'button';
    cardBtn.className = 'work-card';
    const coverSrc = job.previews?.artwork || '';
    cardBtn.innerHTML =
      '<div class="work-cover">' +
      (coverSrc ? `<img alt="" src="${coverSrc}">` : '') +
      '<div class="work-cover-shade"></div>' +
      '<div class="work-badges">' +
      '<span class="work-pill is-live">生成中</span>' +
      `<span class="work-pill is-mono">${job.progress || 0}%</span>` +
      '</div></div>' +
      '<div class="work-body">' +
      '<div class="work-title-row"><h3></h3></div>' +
      '<p class="work-desc"></p>' +
      '<div class="work-foot"><span>查看实时进度 ↑</span><span class="work-foot-spec"></span></div>' +
      '</div>';
    cardBtn.querySelector('h3').textContent = job.title || 'AI 生成中…';
    cardBtn.querySelector('.work-desc').textContent =
      job.prompt || 'Antigravity 正在执行原画、RGBA 分层与 60fps 视差渲染…';
    cardBtn.querySelector('.work-foot-spec').textContent = job.aspectRatio || '9:16';
    cardBtn.addEventListener('click', () => {
      activeJobId = job.id;
      renderJobState(job);
      startPolling(job.id);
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
  immersive.showModal();
  card?.setActive(false);
  if (!large && currentScene) {
    large = mountParallax(
      $('.immersive-plane'),
      currentScene,
      $('.immersive-stage')
    );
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
    genSubmit.disabled = false;
  } else if (serverReachable) {
    studioBridgeText.textContent = '本地服务在线 · 未绑定 Antigravity';
    offlineBanner.hidden = false;
    genSubmit.disabled = true;
  } else {
    studioBridgeText.textContent = '静态离线模式';
    offlineBanner.hidden = false;
    genSubmit.disabled = true;
  }
}

function renderJobState(job) {
  if (!job) return;
  $('#monitor-title').textContent = job.title || 'AI 视差壁纸';
  $('#monitor-progress').style.width = `${job.progress || 0}%`;

  const badge = $('#monitor-badge');
  badge.classList.remove('is-running', 'is-done', 'is-warn');
  if (job.status === 'completed') {
    badge.textContent = '已完成 100%';
    badge.classList.add('is-done');
    lastCompletedScene = job.scene || lastCompletedScene;
  } else if (job.status === 'running') {
    badge.textContent = job.waitingSubagents
      ? `生图拆层中 ${job.progress || 0}%`
      : `生成中 ${job.progress || 0}%`;
    badge.classList.add('is-running');
  } else {
    badge.textContent = job.status === 'cancelled' ? '已取消' : '已暂停 / 未完成';
    badge.classList.add('is-warn');
  }

  const list = $('#pipeline-steps');
  list.innerHTML = '';
  (job.stages || []).forEach((stage) => {
    const li = document.createElement('li');
    if (stage.done) li.classList.add('is-done');
    else if (job.activeStage === stage.key && job.status === 'running')
      li.classList.add('is-active');
    li.innerHTML = '<span class="step-dot"></span><span></span>';
    li.querySelector('span:last-child').textContent = stage.label;
    list.append(li);
  });

  const previews = job.previews || {};
  const hasArt = Boolean(previews.artwork);
  const hasQa = Boolean(previews.layersQa);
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
  if (job.conversationId) {
    $('#monitor-meta').hidden = false;
    $('#monitor-conv-id').textContent = job.conversationId;
  }
}

monitorOpenWork?.addEventListener('click', () => {
  if (lastCompletedScene) showDetail(lastCompletedScene, true);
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
    const stateLabel =
      job.status === 'completed'
        ? '已完成 · 点击预览'
        : job.status === 'running'
          ? `生成中 ${job.progress}%`
          : '未完成';
    btn.innerHTML =
      '<span class="history-item-title"></span><span class="history-item-state"></span>';
    btn.querySelector('.history-item-title').textContent = job.title || job.id;
    btn.querySelector('.history-item-state').textContent = stateLabel;
    btn.addEventListener('click', () => {
      activeJobId = job.id;
      renderJobState(job);
      if (job.scene) {
        showDetail(job.scene, true);
      } else if (job.status === 'running') {
        startPolling(job.id);
      }
    });
    list.append(btn);
  });
}

async function pollJobOnce(jobId) {
  try {
    const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, {
      cache: 'no-store'
    });
    if (!res.ok) return;
    const data = await res.json();
    if (!data.ok || !data.job) return;
    const job = data.job;
    renderJobState(job);

    // Update job in recentJobs & gallery card live progress
    const idx = recentJobs.findIndex((j) => j.id === job.id);
    if (idx >= 0) recentJobs[idx] = job;
    else recentJobs.unshift(job);
    renderGallery();
    renderHistory(recentJobs);

    if (job.status === 'completed') {
      stopPolling();
      genSubmit.disabled = !studioConnected;
      genSubmitText.textContent = '发送至 Antigravity 生成壁纸';
      await refreshStatus(false);
      if (job.scene) {
        lastCompletedScene = job.scene;
        showMessage(`「${job.scene.title}」已生成完毕并加入作品库！点击右侧「进入 3D 视差预览」或下方卡片即可体验。`);
      }
    } else if (job.status !== 'running') {
      stopPolling();
      genSubmit.disabled = !studioConnected;
      genSubmitText.textContent = '发送至 Antigravity 生成壁纸';
      await refreshStatus(false);
    }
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
  pollTimer = setInterval(() => pollJobOnce(jobId), 3500);
}

async function refreshStatus(autoAttachRunning = true) {
  if (location.protocol === 'file:') {
    setBridgeState(false, false);
    availableScenes = window.parallaxScene ? [normalizeScene(window.parallaxScene)] : [];
    renderGallery();
    syncRouteFromHash();
    return;
  }
  try {
    const res = await fetch('/api/status', { cache: 'no-store' });
    if (!res.ok) throw new Error('status not ok');
    const data = await res.json();
    setBridgeState(Boolean(data.connected), true);
    availableScenes = (data.scenes || []).map(normalizeScene);
    if (availableScenes.length === 0 && window.parallaxScene) {
      availableScenes = [normalizeScene(window.parallaxScene)];
    }
    recentJobs = data.jobs || [];
    renderGallery();
    renderHistory(recentJobs);
    if (autoAttachRunning && !activeJobId && recentJobs.length > 0) {
      const running = recentJobs.find((j) => j.status === 'running');
      if (running) {
        renderJobState(running);
        startPolling(running.id);
      } else {
        renderJobState(recentJobs[0]);
      }
    }
    syncRouteFromHash();
  } catch (_) {
    setBridgeState(false, false);
    availableScenes = window.parallaxScene ? [normalizeScene(window.parallaxScene)] : [];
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
  if (!file) return;
  if (!/^image\/(png|jpeg|webp)$/i.test(file.type)) {
    showMessage('仅支持 PNG、JPG 或 WebP 图片。', true);
    return;
  }
  if (file.size > 15 * 1024 * 1024) {
    showMessage('图片大小请控制在 15 MB 以内。', true);
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    uploadedDataUrl = String(reader.result || '');
    uploadThumb.src = uploadedDataUrl;
    uploadName.textContent = file.name;
    uploadEmpty.hidden = true;
    uploadPreview.hidden = false;
    clearMessage();
  };
  reader.readAsDataURL(file);
}

uploadZone?.addEventListener('click', (e) => {
  if (e.target.closest('#upload-clear')) return;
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
uploadClear?.addEventListener('click', () => {
  uploadedDataUrl = null;
  genFile.value = '';
  uploadThumb.removeAttribute('src');
  uploadPreview.hidden = true;
  uploadEmpty.hidden = false;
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

// Submit to Antigravity bridge
genForm?.addEventListener('submit', async (e) => {
  e.preventDefault();
  clearMessage();
  if (!studioConnected) {
    showMessage('请先通过 Antigravity 启动 studio_server.py 后再提交生成任务。', true);
    return;
  }
  const prompt = genPrompt.value.trim();
  if (!prompt && !uploadedDataUrl) {
    showMessage('请先填写壁纸创意描述，或上传一张参考原图。', true);
    genPrompt.focus();
    return;
  }

  genSubmit.disabled = true;
  genSubmitText.textContent = '正在派发至 Antigravity…';
  try {
    const res = await fetch('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt,
        title: genTitle.value.trim(),
        subject: genSubject.value.trim(),
        aspectRatio: genAspect.value,
        fx: genFx.value,
        model: genModel.value,
        imageDataUrl: uploadedDataUrl
      })
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    showMessage('任务已成功发送至 Google Antigravity！正在实时追踪绘稿、拆层与渲染进度…');
    renderJobState(data.job);
    startPolling(data.job.id);
    refreshStatus(false);
    genSubmitText.textContent = 'Antigravity 生成中…';
  } catch (err) {
    showMessage(`发送失败：${err.message}`, true);
    genSubmit.disabled = !studioConnected;
    genSubmitText.textContent = '发送至 Antigravity 生成壁纸';
  }
});

// Boot with built-in scene in gallery immediately, then sync live server
if (window.parallaxScene) {
  availableScenes = [normalizeScene(window.parallaxScene)];
  renderGallery();
}
refreshStatus(true);
