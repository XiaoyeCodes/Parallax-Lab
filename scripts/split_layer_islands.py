#!/usr/bin/env python3
"""Intelligently split an RGBA layer containing disconnected elements (clouds, petals,
lanterns, birds, floating props) into multiple lossless depth-graduated sub-layers
with distinct Z-depths and parallax motion—at zero AI/API cost.

Can be invoked either:
  - Explicitly on one layer:  python split_layer_islands.py --task-dir <dir> --layer L3.png --groups 3
  - Automatically across a task's atmospheric layers: python split_layer_islands.py --task-dir <dir> --auto
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

DEPTH_SUFFIXES = {
    2: [("far", "远景"), ("near", "近景")],
    3: [("far", "远景"), ("mid", "中景"), ("near", "近景")],
    4: [("far", "远景"), ("midfar", "中远"), ("midnear", "中近"), ("near", "近景")],
}

ATMOSPHERIC_KEYWORDS = (
    "cloud", "mist", "fog", "petal", "flower", "sakura", "blossom", "leaf", "leaves",
    "note", "bird", "lantern", "butterfly", "fairy", "spark", "wind", "dandelion",
    "feather", "bubble", "jellyfish", "snow", "flake", "floating", "particle",
    "云", "雾", "花", "樱", "叶", "音符", "鸟", "灯", "蝶", "风", "絮", "泡", "雪", "浮", "尘",
)
HERO_KEYWORDS = (
    "hero", "girl", "boy", "miku", "character", "witch", "person", "portrait", "subject",
    "主角", "少女", "人物", "初音", "主体",
)


def cluster_1d_optimal(values: list[float], k: int) -> list[int]:
    """Exact optimal 1D variance-minimizing partitioning of sorted/unsorted values into k clusters."""
    n = len(values)
    k = max(1, min(k, n))
    order = sorted(range(n), key=lambda i: values[i])
    svals = [values[i] for i in order]

    prefix = [0.0] * (n + 1)
    prefix2 = [0.0] * (n + 1)
    for i, v in enumerate(svals):
        prefix[i + 1] = prefix[i] + v
        prefix2[i + 1] = prefix2[i] + v * v

    def cost(a: int, b: int) -> float:
        cnt = b - a
        if cnt <= 1:
            return 0.0
        s = prefix[b] - prefix[a]
        s2 = prefix2[b] - prefix2[a]
        return max(0.0, s2 - (s * s) / cnt)

    dp = [[math.inf] * (n + 1) for _ in range(k + 1)]
    back = [[0] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0.0

    for c in range(1, k + 1):
        for j in range(c, n + 1):
            for i in range(c - 1, j):
                val = dp[c - 1][i] + cost(i, j)
                if val < dp[c][j]:
                    dp[c][j] = val
                    back[c][j] = i

    bounds = []
    cur = n
    for c in range(k, 0, -1):
        prev = back[c][cur]
        bounds.append((prev, cur))
        cur = prev
    bounds.reverse()

    labels = [0] * n
    for cid, (a, b) in enumerate(bounds):
        for pos in range(a, b):
            labels[order[pos]] = cid
    return labels


def extract_islands(rgba: np.ndarray, alpha_thresh: int = 12, dilate_px: int = 17, min_area: int = 350) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Find connected visual islands in an RGBA image."""
    h, w, _ = rgba.shape
    alpha = rgba[..., 3]
    mask = (alpha > alpha_thresh).astype(np.uint8)
    if mask.sum() == 0:
        return np.zeros((h, w), dtype=np.int32), []

    ksize = max(3, dilate_px | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    dilated = cv2.dilate(mask, kernel, iterations=1)
    num, comp_map, stats, centroids = cv2.connectedComponentsWithStats(dilated)

    islands: list[dict[str, Any]] = []
    for cid in range(1, num):
        area = int(stats[cid, cv2.CC_STAT_AREA])
        if area < min_area:
            continue
        x = int(stats[cid, cv2.CC_STAT_LEFT])
        y = int(stats[cid, cv2.CC_STAT_TOP])
        bw = int(stats[cid, cv2.CC_STAT_WIDTH])
        bh = int(stats[cid, cv2.CC_STAT_HEIGHT])
        cx, cy = float(centroids[cid][0]), float(centroids[cid][1])
        islands.append({
            "cid": cid,
            "area": area,
            "x": x,
            "y": y,
            "w": bw,
            "h": bh,
            "cx_norm": cx / w,
            "cy_norm": cy / h,
        })

    return comp_map, islands


def compute_nearness_scores(islands: list[dict[str, Any]]) -> list[float]:
    """Combine vertical perspective position (70%) + log apparent area (30%) into [0..1] nearness."""
    if not islands:
        return []
    log_areas = [math.log(max(1.0, float(isl["area"]))) for isl in islands]
    a_min, a_max = min(log_areas), max(log_areas)
    a_span = max(1e-6, a_max - a_min)

    ys = [isl["cy_norm"] for isl in islands]
    y_min, y_max = min(ys), max(ys)
    y_span = max(1e-6, y_max - y_min)

    scores = []
    for isl, la in zip(islands, log_areas):
        yn = (isl["cy_norm"] - y_min) / y_span
        an = (la - a_min) / a_span
        scores.append(0.72 * yn + 0.28 * an)
    return scores


def assign_pixels_to_groups(
    rgba: np.ndarray,
    comp_map: np.ndarray,
    islands: list[dict[str, Any]],
    island_groups: list[int],
    k: int,
) -> list[np.ndarray]:
    """Losslessly partition all non-zero alpha pixels into k RGBA images whose sum equals original."""
    h, w, _ = rgba.shape
    alpha = rgba[..., 3]
    valid = alpha > 0

    group_map = np.full((h, w), -1, dtype=np.int16)
    for isl, g in zip(islands, island_groups):
        group_map[comp_map == isl["cid"]] = g

    # Assign any faint stray alpha pixels outside dilated major islands to nearest island centroid
    unassigned = valid & (group_map < 0)
    if unassigned.any() and islands:
        uy, ux = np.where(unassigned)
        centers = np.array([[isl["cx_norm"] * w, isl["cy_norm"] * h] for isl in islands], dtype=np.float32)
        pts = np.stack([ux.astype(np.float32), uy.astype(np.float32)], axis=1)
        d2 = ((pts[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        nearest_idx = np.argmin(d2, axis=1)
        group_arr = np.array(island_groups, dtype=np.int16)
        group_map[uy, ux] = group_arr[nearest_idx]

    outputs = []
    for g in range(k):
        out = np.zeros_like(rgba)
        sel = valid & (group_map == g)
        out[sel] = rgba[sel]
        outputs.append(out)
    return outputs


def suggest_z_band(base_z: float, k: int, hero_z: float | None, min_z: float, max_z: float) -> list[float]:
    """Compute physically graduated Z values (far -> near) for k sub-layers."""
    # If splitting a midground cloud/atmospheric layer around a hero, straddle behind AND in front of hero!
    if hero_z is not None and 0.65 * hero_z <= base_z <= 2.4 * hero_z and k >= 2:
        far_z = min(max(base_z * 1.24, hero_z * 1.75), max_z * 0.85)
        near_z = max(min(hero_z * 0.76, base_z * 0.56), 560.0)
        if far_z <= near_z + 180:
            far_z = base_z + 320.0
            near_z = max(500.0, base_z - 320.0)
        if k == 2:
            return [round(far_z, 0), round(near_z, 0)]
        mid_z = round(hero_z * 1.32, 0)
        if not (near_z + 140 < mid_z < far_z - 140):
            mid_z = round((far_z + near_z) * 0.52, 0)
        return [round(far_z, 0), mid_z, round(near_z, 0)]

    # General graduated spread around base_z
    spread_hi = min(base_z * 1.28, max_z * 0.92 if max_z > base_z else base_z + 420.0)
    spread_lo = max(base_z * 0.72, 460.0)
    if k == 2:
        return [round(spread_hi, 0), round(spread_lo, 0)]
    return [round(spread_hi - (spread_hi - spread_lo) * (i / (k - 1)), 0) for i in range(k)]


def scale_motion(base_motion: dict[str, Any] | None, group_idx: int, k: int) -> dict[str, Any] | None:
    if not base_motion:
        return None
    # Farther sub-layers move gently; nearer sub-layers drift slightly faster with phase offset
    factor = 0.65 + 0.7 * (group_idx / max(1, k - 1))
    out = dict(base_motion)
    for key in ("bob_x", "bob_y", "rot_deg"):
        if key in out and out[key] is not None:
            out[key] = round(float(out[key]) * factor, 2)
    out["phase"] = round(float(out.get("phase", 0.0)) + group_idx * 1.15, 2)
    return out


def split_single_layer(
    task_dir: Path,
    layer_file: str,
    groups: int | str = "auto",
    sort_by_z: bool = True,
) -> dict[str, Any]:
    task_dir = task_dir.resolve()
    layers_dir = task_dir / "layers"
    cfg_path = task_dir / "scene_config.json"
    profile_path = task_dir / "profile.json"

    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing scene_config.json in {task_dir}")
    src_path = layers_dir / layer_file
    if not src_path.is_file():
        raise FileNotFoundError(f"Layer file not found: {src_path}")

    im = Image.open(src_path)
    if im.mode not in ("RGBA", "LA"):
        raise ValueError("实心不透明背景底图不支持按透明孤岛细拆，请选择带透明通道的前景/中景图层。")

    rgba = np.asarray(im.convert("RGBA"))
    alpha0_pct = float((rgba[..., 3] == 0).mean() * 100.0)
    if alpha0_pct < 5.0:
        raise ValueError("该图层几乎没有透明区域，无法按独立元素细拆。")

    comp_map, islands = extract_islands(rgba)
    if len(islands) < 2:
        raise ValueError("该图层只有一个连通主体，无法继续拆分为多个独立景深元素。")

    scores = compute_nearness_scores(islands)
    if groups == "auto":
        y_vals = [isl["cy_norm"] for isl in islands]
        y_span = max(y_vals) - min(y_vals)
        if len(islands) >= 5 and y_span >= 0.42:
            k = 3
        else:
            k = 2
    else:
        k = max(2, min(int(groups), min(4, len(islands))))

    island_groups = cluster_1d_optimal(scores, k)
    sub_rgba_list = assign_pixels_to_groups(rgba, comp_map, islands, island_groups, k)

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg_layers = cfg.get("layers", [])
    target_idx = next((i for i, l in enumerate(cfg_layers) if l.get("file") == layer_file), None)
    if target_idx is None:
        raise ValueError(f"Layer {layer_file} not found in scene_config.json")

    profile = json.loads(profile_path.read_text(encoding="utf-8-sig")) if profile_path.is_file() else {}
    labels = list(profile.get("layers") or [Path(l["file"]).stem for l in cfg_layers])
    while len(labels) < len(cfg_layers):
        labels.append(Path(cfg_layers[len(labels)]["file"]).stem)

    # Identify hero layer Z if present so clouds/elements can naturally straddle behind & in front of hero
    hero_z = None
    all_zs = [float(l.get("z", 1000)) for l in cfg_layers]
    for idx, (l_item, lbl) in enumerate(zip(cfg_layers, labels)):
        if idx == target_idx:
            continue
        txt = f"{lbl} {l_item.get('file', '')}".lower()
        if any(kw in txt for kw in HERO_KEYWORDS):
            hero_z = float(l_item.get("z", 900))
            break

    base_entry = cfg_layers[target_idx]
    base_label = re.sub(r"\s*·\s*(远景|中景|中远|中近|近景)$", "", labels[target_idx]).strip()
    base_z = float(base_entry.get("z", 1200))
    z_values = suggest_z_band(base_z, k, hero_z, min(all_zs), max(all_zs))
    suffix_pairs = DEPTH_SUFFIXES.get(k, [(f"p{i+1}", f"第{i+1}层") for i in range(k)])

    stem = Path(layer_file).stem
    new_entries = []
    new_labels = []
    created_files = []

    for g_idx, (sub_arr, z_val, (tag, cn_tag)) in enumerate(zip(sub_rgba_list, z_values, suffix_pairs)):
        out_name = f"{stem}_{tag}.png"
        # Avoid name collision if re-splitting an already split sub-layer
        counter = 2
        while (layers_dir / out_name).exists() and out_name == layer_file:
            out_name = f"{stem}_{tag}{counter}.png"
            counter += 1
        Image.fromarray(sub_arr, mode="RGBA").save(layers_dir / out_name)
        created_files.append(out_name)

        entry: dict[str, Any] = {"file": out_name, "z": float(z_val)}
        if base_entry.get("blur_sigma"):
            # Slightly more blur for far sub-layer, crisp for near sub-layer
            b_mul = 1.15 if g_idx == 0 else (0.5 if g_idx < k - 1 else 0.0)
            b_val = round(float(base_entry["blur_sigma"]) * b_mul, 2)
            if b_val > 0:
                entry["blur_sigma"] = b_val
        m = scale_motion(base_entry.get("motion"), g_idx, k)
        if m:
            entry["motion"] = m
        new_entries.append(entry)
        new_labels.append(f"{base_label} · {cn_tag}")

    # Replace original entry with the k sub-layers
    combined = list(zip(cfg_layers, labels))
    combined[target_idx:target_idx + 1] = list(zip(new_entries, new_labels))

    if sort_by_z:
        # Keep L1 (index 0 opaque background) anchored at bottom, sort remaining RGBA layers by descending Z
        base_bg = combined[0]
        rest = sorted(combined[1:], key=lambda pair: float(pair[0].get("z", 1000)), reverse=True)
        combined = [base_bg] + rest

    cfg["layers"] = [pair[0] for pair in combined]
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    profile["layers"] = [pair[1] for pair in combined]
    profile.pop("thumbnail_crops", None)  # Let build_wallpaper_site auto-crop each split island tightly!
    profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "ok": True,
        "source_layer": layer_file,
        "islands_found": len(islands),
        "groups_created": k,
        "created_files": created_files,
        "layers": [{"file": e["file"], "label": lbl, "z": e["z"]} for e, lbl in combined],
    }


def auto_split_task(task_dir: Path, max_total_layers: int = 7) -> list[dict[str, Any]]:
    """Automatically split multi-island atmospheric RGBA layers (clouds, petals, etc.) in a task."""
    task_dir = task_dir.resolve()
    cfg_path = task_dir / "scene_config.json"
    profile_path = task_dir / "profile.json"
    if not cfg_path.is_file():
        return []

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg_layers = cfg.get("layers", [])
    profile = json.loads(profile_path.read_text(encoding="utf-8-sig")) if profile_path.is_file() else {}
    labels = list(profile.get("layers") or [Path(l["file"]).stem for l in cfg_layers])

    results = []
    candidates = []
    for idx, l_item in enumerate(cfg_layers):
        if idx == 0:
            continue
        fname = l_item.get("file", "")
        lbl = labels[idx] if idx < len(labels) else fname
        txt = f"{lbl} {fname}".lower()
        if any(kw in txt for kw in HERO_KEYWORDS):
            continue
        is_atmo = any(kw in txt for kw in ATMOSPHERIC_KEYWORDS)
        p = task_dir / "layers" / fname
        if not p.is_file():
            continue
        im = Image.open(p)
        if im.mode not in ("RGBA", "LA"):
            continue
        rgba = np.asarray(im.convert("RGBA"))
        _, islands = extract_islands(rgba)
        if len(islands) < 3:
            continue
        ys = [isl["cy_norm"] for isl in islands]
        y_span = max(ys) - min(ys)
        if (is_atmo and y_span >= 0.32) or (len(islands) >= 5 and y_span >= 0.45):
            candidates.append((y_span * len(islands), fname, 3 if len(islands) >= 5 and y_span >= 0.45 else 2))

    # Split strongest candidates first without exceeding max_total_layers
    candidates.sort(reverse=True)
    current_count = len(cfg_layers)
    for _, fname, want_k in candidates:
        budget = max_total_layers - current_count
        if budget < 1:
            break
        k = min(want_k, budget + 1)
        try:
            res = split_single_layer(task_dir, fname, groups=k, sort_by_z=True)
            results.append(res)
            current_count += (k - 1)
        except Exception:
            continue
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", type=Path, required=True, help="Path to YYYYMMDD_HHMMSS task directory")
    parser.add_argument("--layer", default=None, help="Specific RGBA layer filename in layers/ to split (e.g. L3.png)")
    parser.add_argument("--groups", default="auto", help="Number of depth bands (2, 3, 4, or auto)")
    parser.add_argument("--auto", action="store_true", help="Automatically split eligible atmospheric multi-island layers")
    parser.add_argument("--max-layers", type=int, default=7, help="Max total layers in --auto mode (default: 7)")
    args = parser.parse_args()

    if args.auto:
        out = auto_split_task(args.task_dir, max_total_layers=args.max_layers)
        print(json.dumps({"ok": True, "splits": out}, ensure_ascii=False, indent=2))
    elif args.layer:
        g: int | str = args.groups if args.groups == "auto" else int(args.groups)
        res = split_single_layer(args.task_dir, args.layer, groups=g, sort_by_z=True)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        raise SystemExit("Specify either --layer <filename> or --auto")


if __name__ == "__main__":
    main()
