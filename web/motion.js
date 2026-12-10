/* Shared by the studio and the offline wallpaper. Layers are in painter's order. */
function mountParallax(plane, scene, surface = plane) {
  const art = document.createElement('div');
  art.className = 'scene-art';
  plane.append(art);
  const inverse = scene.layers.map((layer) => 1 / layer.z);
  const far = Math.min(...inverse);
  const span = Math.max(...inverse) - far || 1;
  const layers = scene.layers.map((layer, i) => {
    const image = new Image();
    image.alt = '';
    image.draggable = false;
    image.src = layer.src;
    art.append(image);
    return { image, depth: (inverse[i] - far) / span };
  });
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
        ? [Math.sin(elapsed * 0.7) * 0.53, Math.sin(elapsed * 1.4) * 0.28]
        : [0, 0]);
    const ease = 1 - Math.exp(-11 * dt);
    x += (aim[0] - x) * ease;
    y += (aim[1] - y) * ease;
    art.style.transform = `rotateX(${-y * strength * 8}deg) rotateY(${x * strength * 11}deg)`;
    for (const { image, depth } of layers) {
      const shift = (depth - 0.35) * strength;
      image.style.transform = `translate3d(${-x * shift * 5.5}%, ${-y * shift * 3.1}%, 0) scale(1.12)`;
    }
    if (playing || Math.abs(aim[0] - x) + Math.abs(aim[1] - y) > 0.001)
      schedule();
    else last = 0;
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
  surface.addEventListener('pointerdown', follow);
  surface.addEventListener('pointermove', follow);
  surface.addEventListener('pointerleave', release);
  surface.addEventListener('pointercancel', release);
  surface.addEventListener('pointerup', onPointerUp);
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
    destroy() {
      active = false;
      if (frame) {
        cancelAnimationFrame(frame);
        frame = 0;
      }
      surface.removeEventListener('pointerdown', follow);
      surface.removeEventListener('pointermove', follow);
      surface.removeEventListener('pointerleave', release);
      surface.removeEventListener('pointercancel', release);
      surface.removeEventListener('pointerup', onPointerUp);
      document.removeEventListener('visibilitychange', onVisibility);
      art.remove();
    }
  };
}
