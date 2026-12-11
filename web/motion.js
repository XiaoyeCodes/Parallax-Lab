/* Shared by the studio and the offline wallpaper. Layers are in painter's order. */
function mountParallax(plane, scene, surface = plane, { trackArtworkOnly = false } = {}) {
  const art = document.createElement('div');
  art.className = 'scene-art';
  plane.append(art);
  // Hit-test the visible, tilted artwork while measuring input against the stable plane.
  const input = trackArtworkOnly ? art : surface;
  if (trackArtworkOnly) art.style.pointerEvents = 'auto';

  // Keep a fixed convergence plane. Moving the nearest or farthest layer
  // must change its displacement without changing the other layers.
  const convergenceZ = 1600;
  const sceneW = Math.max(1, Number(scene.width) || 1080);
  const sceneH = Math.max(1, Number(scene.height) || 1920);
  const loopDur = Math.max(2, Number(scene.duration) || 8);

  const layersByKey = new Map();
  let layers = [];

  function syncLayerModels(list) {
    const retained = new Set();
    const next = list.map((layer, i) => {
      const key = layer.file || layer.src;
      retained.add(key);
      let entry = layersByKey.get(key);
      if (!entry) {
        const image = new Image();
        image.alt = '';
        image.draggable = false;
        image.src = layer.src;
        entry = { key, image, depth: 0, motion: null, src: layer.src };
        layersByKey.set(key, entry);
      } else if (entry.src !== layer.src) {
        entry.src = layer.src;
        entry.image.src = layer.src;
      }
      const z = Math.max(100, Number(layer.z) || 1000);
      entry.depth = 1.6 * (convergenceZ - z) / (convergenceZ + z);
      const blur = Number(layer.blur_sigma || 0);
      entry.image.style.filter = blur > 0 ? `blur(${(blur * 0.95).toFixed(2)}px)` : '';
      entry.motion = layer.motion ? { ...layer.motion } : null;
      if (
        entry.motion &&
        Array.isArray(entry.motion.rot_pivot) &&
        entry.motion.rot_pivot.length === 2
      ) {
        entry.image.style.transformOrigin = `${(entry.motion.rot_pivot[0] * 100).toFixed(1)}% ${(entry.motion.rot_pivot[1] * 100).toFixed(1)}%`;
      } else {
        entry.image.style.transformOrigin = '';
      }
      if (!entry.motion || !entry.motion.alpha_pulse) {
        entry.image.style.opacity = '';
      }
      if (art.children[i] !== entry.image) {
        art.insertBefore(entry.image, art.children[i] || null);
      }
      return entry;
    });
    for (const [key, entry] of layersByKey) {
      if (!retained.has(key)) {
        entry.image.remove();
        layersByKey.delete(key);
      }
    }
    layers = next;
  }

  syncLayerModels(scene.layers || []);

  let strength = 1,
    playing = !matchMedia('(prefers-reduced-motion: reduce)').matches,
    active = true;
  let x = 0,
    y = 0,
    target = null,
    frame = 0,
    last = 0,
    elapsed = 0;
  const clamp = (value) => Math.min(1, Math.max(-1, value));
  let motionWeight = 0;

  function approach(value, goal, ease) {
    const next = value + (goal - value) * ease;
    return Math.abs(next - goal) < 0.0005 ? goal : next;
  }

  function draw(now) {
    frame = 0;
    if (!active || document.hidden) {
      last = 0;
      return;
    }
    const dt = last ? Math.min((now - last) / 1000, 0.08) : 1 / 60;
    last = now;
    if (playing) elapsed += dt;
    const aim =
      target ||
      (playing
        ? [Math.sin(elapsed * 0.72) * 0.58, Math.sin(elapsed * 1.44) * 0.30]
        : [0, 0]);
    const ease = 1 - Math.exp(-11 * dt);
    x = approach(x, aim[0], ease);
    y = approach(y, aim[1], ease);
    const targetWeight = Number(playing);
    motionWeight = trackArtworkOnly ? approach(motionWeight, targetWeight, ease) : targetWeight;

    art.style.transform = `rotateX(${(-y * strength * 9.2).toFixed(2)}deg) rotateY(${(x * strength * 12.6).toFixed(2)}deg)`;

    const theta = (2 * Math.PI * elapsed) / loopDur;
    const motionScale = motionWeight * Math.min(1.25, 0.45 + 0.55 * strength);

    for (const { image, depth, motion } of layers) {
      const shift = depth * strength;
      let tx = -x * shift * 8.6;
      let ty = -y * shift * 4.8;
      let rot = 0;
      let opacity = 1;

      if (motion && motionScale > 0) {
        const phase = Number(motion.phase || 0);
        if (motion.bob_x) {
          const bx = Number(motion.bob_x) * Math.cos(Number(motion.bob_x_freq || 1) * theta + phase);
          tx += (bx / sceneW) * 100 * motionScale;
        }
        if (motion.bob_y) {
          const by = Number(motion.bob_y) * Math.sin(Number(motion.bob_y_freq || 2) * theta + phase);
          ty += (by / sceneH) * 100 * motionScale;
        }
        if (motion.rot_deg) {
          rot = Number(motion.rot_deg) * Math.sin(Number(motion.rot_freq || 1) * theta + phase) * motionScale;
        }
        if (motion.alpha_pulse) {
          const p = Number(motion.alpha_pulse) * motionWeight;
          opacity = (1 - p) + p * (0.5 + 0.5 * Math.sin(Number(motion.pulse_freq || 3) * theta));
        }
      }

      // Dynamic overscan scale prevents any edge gap even at 1.5x depth strength
      const padScale = Math.max(1.15, 1.02 + 2 * 0.086 * Math.abs(shift));
      image.style.transform =
        `translate3d(${tx.toFixed(3)}%, ${ty.toFixed(3)}%, 0) scale(${padScale.toFixed(3)})` +
        (rot ? ` rotate(${rot.toFixed(2)}deg)` : '');
      if (motion && motion.alpha_pulse) {
        image.style.opacity = opacity.toFixed(3);
      }
    }

    if (playing || x !== aim[0] || y !== aim[1] || motionWeight !== targetWeight) {
      schedule();
    } else {
      last = 0;
    }
  }

  function schedule() {
    if (!frame && active && !document.hidden)
      frame = requestAnimationFrame(draw);
  }
  function aimAt(a, b) {
    target = [clamp(a), clamp(b)];
    schedule();
  }
  function release() {
    target = null;
    schedule();
  }
  function follow(event) {
    // Touch and pen drags can stay captured after leaving the image.
    if (trackArtworkOnly && event.buttons && !art.contains(document.elementFromPoint(event.clientX, event.clientY))) {
      release();
      return;
    }
    const box = surface.getBoundingClientRect();
    if (box.width && box.height)
      aimAt(
        ((event.clientX - box.left) * 2) / box.width - 1,
        ((event.clientY - box.top) * 2) / box.height - 1
      );
  }
  function onPointerUp(event) {
    if (event.pointerType !== 'mouse') release();
  }
  function onVisibility() {
    last = 0;
    schedule();
  }
  input.addEventListener('pointerdown', follow);
  input.addEventListener('pointermove', follow);
  input.addEventListener('pointerleave', release);
  input.addEventListener('pointercancel', release);
  input.addEventListener('pointerup', onPointerUp);
  document.addEventListener('visibilitychange', onVisibility);
  schedule();

  return {
    aimAt,
    release,
    setLayer(index, visible) {
      if (layers[index]) layers[index].image.hidden = !visible;
    },
    setStrength(value) {
      strength = value;
      schedule();
    },
    setPlaying(value) {
      playing = value;
      schedule();
    },
    setActive(value) {
      active = value;
      last = 0;
      schedule();
    },
    updateLayers(nextLayers, visibilityList) {
      syncLayerModels(nextLayers || []);
      if (Array.isArray(visibilityList)) {
        layers.forEach((l, idx) => {
          l.image.hidden = visibilityList[idx] === false;
        });
      }
      schedule();
    },
    destroy() {
      active = false;
      if (frame) {
        cancelAnimationFrame(frame);
        frame = 0;
      }
      input.removeEventListener('pointerdown', follow);
      input.removeEventListener('pointermove', follow);
      input.removeEventListener('pointerleave', release);
      input.removeEventListener('pointercancel', release);
      input.removeEventListener('pointerup', onPointerUp);
      document.removeEventListener('visibilitychange', onVisibility);
      art.remove();
    }
  };
}
