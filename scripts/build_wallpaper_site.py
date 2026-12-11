"""Package an existing layered task as a static website and offline wallpapers."""
import argparse
import base64
import json
import math
import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageOps

WEB = Path(__file__).resolve().parents[1] / "web"
SITE_FILES = ("index.html", "studio.css", "studio.js", "motion.css", "motion.js")
PALETTE = ("#22284b", "#253d58", "#19434f", "#b9b5cd", "#555473")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def embedded(path):
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/webp;base64,{data}"


def build(task, destination, profile):
    config = read_json(task / "scene_config.json")
    width, height = int(config["width"]), int(config["height"])
    items = config["layers"]
    if not items or min(width, height) <= 0:
        raise ValueError("The scene needs positive dimensions and at least one layer.")
    layers = []
    for item in items:
        z = float(item["z"])
        if not math.isfinite(z) or z <= 0:
            raise ValueError("Layer depths must be positive and finite.")
        with Image.open(task / "layers" / item["file"]) as source:
            layers.append(source.convert("RGBA"))
    base_size = layers[0].size
    layers = [im.resize(base_size, Image.Resampling.LANCZOS) if im.size != base_size else im for im in layers]
    with tempfile.TemporaryDirectory() as scratch:
        stage = Path(scratch)
        media = stage / "media"
        media.mkdir()
        scene = {
            "title": profile.get("title", task.name),
            "subtitle": profile.get("subtitle", ""),
            "subject": profile.get("subject", "分层场景"),
            "description": profile.get("description", "移动指针或在画面上拖动，观察每一层随视角发生的位移。"),
            "width": width, "height": height, "fps": config.get("fps", 60),
            "duration": config.get("duration", 8), "layers": [],
            "backdrop": "media/backdrop.webp",
        }
        labels = profile.get("layers", [])
        crops = profile.get("thumbnail_crops", [])
        composite = Image.new("RGBA", base_size)
        for i, (im, item) in enumerate(zip(layers, items)):
            composite.alpha_composite(im)
            name = f"layer-{i + 1}.webp"
            im.save(media / name, quality=90, method=5)
            bounds = im.getbbox()
            if i < len(crops):
                bounds = tuple(round(v * base_size[j % 2]) for j, v in enumerate(crops[i]))
            thumb = ImageOps.fit(
                im.crop(bounds),
                (440, 252),
                centering=(0.5, 0.14 if i == 0 and i >= len(crops) else 0.42),
            )
            tile = Image.new("RGB", thumb.size, PALETTE[i % len(PALETTE)])
            tile.paste(thumb, mask=thumb.getchannel("A"))
            thumb_name = f"detail-{i + 1}.webp"
            tile.save(media / thumb_name, quality=88)
            layer_entry = {
                "file": item["file"],
                "label": labels[i] if i < len(labels) else Path(item["file"]).stem,
                "z": item["z"],
                "src": f"media/{name}",
                "thumb": f"media/{thumb_name}",
            }
            if item.get("blur_sigma"):
                layer_entry["blur_sigma"] = item["blur_sigma"]
            if item.get("motion"):
                layer_entry["motion"] = item["motion"]
            scene["layers"].append(layer_entry)
        composite.convert("RGB").resize((width, height), Image.Resampling.LANCZOS).save(media / "wallpaper.jpg", quality=94)
        backdrop = ImageOps.fit(layers[0].convert("RGB"), (1500, 640), centering=(0.5, 0.02))
        if "skyline_layer" in profile:
            city = layers[profile["skyline_layer"]]
            # Ignore almost invisible alpha noise outside the skyline.
            bounds = city.getchannel("A").point(lambda a: 255 if a > 48 else 0).getbbox()
            city = ImageOps.fit(city.crop(bounds), (1500, 185), centering=(0.5, 0.0))
            backdrop.paste(city, (0, 455), city)
        backdrop.save(media / "backdrop.webp", quality=89)
        movie = task / "output" / config.get("output_name", "parallax_25d_60fps.mp4")
        if movie.is_file():
            shutil.copyfile(movie, media / "scene.mp4")
            scene["movie"] = "media/scene.mp4"

        # A single offline HTML file also works in Android hosts that only accept one document.
        portable = dict(scene, backdrop=embedded(media / "backdrop.webp"))
        portable["layers"] = [
            {
                "z": l["z"],
                "src": embedded(stage / l["src"]),
                **({"blur_sigma": l["blur_sigma"]} if l.get("blur_sigma") else {}),
                **({"motion": l["motion"]} if l.get("motion") else {}),
            }
            for l in scene["layers"]
        ]
        source = (WEB / "wallpaper.template.html").read_text(encoding="utf-8")
        source = source.replace("/*__MOTION_CSS__*/", (WEB / "motion.css").read_text(encoding="utf-8"))
        source = source.replace("/*__MOTION_JS__*/", (WEB / "motion.js").read_text(encoding="utf-8"))
        source = source.replace("/*__SCENE__*/", json.dumps(portable, ensure_ascii=False).replace("<", r"\u003c"))
        (media / "wallpaper.html").write_text(source, encoding="utf-8")
        lively = {"AppVersion": "2.0.0.0", "Title": scene["title"], "Desc": scene["description"],
                  "Author": "Parallax Lab", "Type": 1, "FileName": "index.html",
                  "Thumbnail": "thumbnail.jpg", "IsAbsolutePath": False}
        with ZipFile(media / "lively-wallpaper.zip", "w", ZIP_DEFLATED) as package:
            package.writestr("LivelyInfo.json", json.dumps(lively, ensure_ascii=False))
            package.write(media / "wallpaper.html", "index.html")
            preview = composite.convert("RGB")
            preview.thumbnail((480, 480))
            preview.save(stage / "thumbnail.jpg")
            package.write(stage / "thumbnail.jpg", "thumbnail.jpg")
        (stage / "scene.js").write_text("window.parallaxScene = " + json.dumps(scene, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
        for name in SITE_FILES:
            shutil.copyfile(WEB / name, stage / name)
        (destination / "media").mkdir(parents=True, exist_ok=True)
        for file in [*media.iterdir(), *(stage / name for name in SITE_FILES), stage / "scene.js"]:
            dest = destination / file.relative_to(stage)
            # Replace individual files atomically, including when rebuilding on a different drive.
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as temporary:
                with file.open("rb") as src:
                    shutil.copyfileobj(src, temporary)
            Path(temporary.name).replace(dest)
    print(destination / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="Default: TASK/output/site")
    parser.add_argument("--profile", type=Path, help="Optional titles, layer names and art direction JSON")
    args = parser.parse_args()
    build(args.task.resolve(), (args.out or args.task / "output" / "site").resolve(),
          read_json(args.profile) if args.profile else {})
