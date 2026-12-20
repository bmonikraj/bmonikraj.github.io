"""Render the Manim scenes for one blog post and copy the finished videos into it.

First time only, build the environment (Cairo from source, all inside this folder):
    ./setup.sh

    uv run python render.py <post>           # 720p, the quality used on the site
    uv run python render.py <post> --preview  # 480p, quicker while editing

<post> is a folder name under scenes/, matching content/blog/<post>/. Every Scene
class in scenes/<post>/*.py is rendered. For each one, content/blog/<post>/ receives
<scene-name>.mp4 and a <scene-name>.jpg poster (the last frame), named in kebab case,
e.g. WeightsAsGraph -> weights-as-graph.mp4. Manim's own cache stays in media/.
"""

import argparse
import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOG = HERE.parent / "content" / "blog"
MEDIA = HERE / "media"


def kebab(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def scenes_in(path):
    """Names of classes in a file that subclass Scene (or another *Scene class)."""
    tree = ast.parse(path.read_text())
    return [n.name for n in tree.body if isinstance(n, ast.ClassDef)
            and any(getattr(b, "id", "").endswith("Scene") for b in n.bases)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", help="folder under scenes/ and content/blog/")
    ap.add_argument("--preview", action="store_true", help="render at 480p instead of 720p")
    ap.add_argument("--scene", action="append", help="render only this scene (repeatable)")
    args = ap.parse_args()

    src = HERE / "scenes" / args.post
    out = BLOG / args.post
    if not src.is_dir():
        sys.exit(f"No scenes folder: {src}")
    if not out.is_dir():
        sys.exit(f"No blog post folder: {out} (create the post first)")

    quality, res = ("l", "480p15") if args.preview else ("m", "720p30")
    for file in sorted(src.glob("*.py")):
        names = [n for n in scenes_in(file) if not args.scene or n in args.scene]
        if not names:
            continue
        base = [sys.executable, "-m", "manim", "render", f"-q{quality}", "--media_dir", str(MEDIA),
                "--disable_caching", str(file), *names]
        subprocess.run(base, check=True)
        subprocess.run([*base[:4], f"-q{quality}", "-s", "--format", "png", "--media_dir", str(MEDIA),
                        "--disable_caching", str(file), *names], check=True)
        for name in names:
            video = MEDIA / "videos" / file.stem / res / f"{name}.mp4"
            frames = sorted((MEDIA / "images" / file.stem).glob(f"{name}*.png"),
                            key=lambda p: p.stat().st_mtime)
            shutil.copy2(video, out / f"{kebab(name)}.mp4")
            poster = out / f"{kebab(name)}.jpg"
            subprocess.run([sys.executable, "-c",
                            "import sys; from PIL import Image; "
                            "Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2], quality=82)",
                            str(frames[-1]), str(poster)], check=True)
            print(f"  -> {video.name} -> {out.relative_to(HERE.parent)}/{kebab(name)}.mp4 (+ .jpg poster)")


if __name__ == "__main__":
    main()
