"""Render the Manim scenes for one blog post and copy the finished videos into it.

First time only, build the environment (Cairo from source, all inside this folder):
    ./setup.sh

    uv run python render.py <post>           # 720p, the quality used on the site
    uv run python render.py <post> --preview  # 480p, quicker while editing

<post> is a folder name under scenes/, matching content/blog/<post>/. Every Scene
class in scenes/<post>/*.py is rendered. For each one, content/blog/<post>/ receives
<scene-name>.mp4 and a <scene-name>.jpg poster, named in kebab case, e.g.
WeightsAsGraph -> weights-as-graph.mp4. Manim's own cache stays in media/.

The poster is the video's last frame, unless the scene class sets POSTER_AT, a time in
seconds (e.g. POSTER_AT = 10.5). The poster is also the post's thumbnail in the blog list,
unless the post sets extra.thumbnail. Videos are copied with faststart, so the seek bar
works before the whole file has downloaded.

    uv run python render.py <post> --poster-only   # redo posters from the last render
"""

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLOG = HERE.parent / "content" / "blog"
MEDIA = HERE / "media"


def kebab(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()


def scenes_in(path):
    """{name: POSTER_AT or None} for classes in a file that subclass Scene (or *Scene)."""
    tree = ast.parse(path.read_text())
    found = {}
    for n in tree.body:
        if isinstance(n, ast.ClassDef) and any(getattr(b, "id", "").endswith("Scene") for b in n.bases):
            at = None
            for stmt in n.body:
                if (isinstance(stmt, ast.Assign) and any(getattr(t, "id", "") == "POSTER_AT" for t in stmt.targets)):
                    at = float(ast.literal_eval(stmt.value))
            found[n.name] = at
    return found


def frame_at(video, seconds, dest):
    """Save the frame of `video` shown at `seconds` as a JPEG (PyAV comes with Manim)."""
    import av
    with av.open(str(video)) as c:
        stream = c.streams.video[0]
        shown = None
        for frame in c.decode(stream):
            if frame.time is not None and frame.time > seconds:
                break
            shown = frame
        shown.to_image().convert("RGB").save(dest, quality=82)


def copy_faststart(video, dest):
    """Copy `video` with its index (moov) moved to the front, without re-encoding.

    Browsers read the index before they can seek. Manim writes it at the end of the
    file, so without this the seek bar only works once the whole video has loaded.
    """
    import av
    with av.open(str(video)) as src, av.open(str(dest), "w", options={"movflags": "faststart"}) as dst:
        streams = {s.index: dst.add_stream_from_template(s) for s in src.streams if s.type in ("video", "audio")}
        for packet in src.demux(*[s for s in src.streams if s.index in streams]):
            if packet.dts is None:
                continue
            packet.stream = streams[packet.stream.index]
            dst.mux(packet)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("post", help="folder under scenes/ and content/blog/")
    ap.add_argument("--preview", action="store_true", help="render at 480p instead of 720p")
    ap.add_argument("--scene", action="append", help="render only this scene (repeatable)")
    ap.add_argument("--poster-only", action="store_true", help="only redo posters from the last render")
    args = ap.parse_args()

    src = HERE / "scenes" / args.post
    out = BLOG / args.post
    if not src.is_dir():
        sys.exit(f"No scenes folder: {src}")
    if not out.is_dir():
        sys.exit(f"No blog post folder: {out} (create the post first)")

    quality, res = ("l", "480p15") if args.preview else ("m", "720p30")
    for file in sorted(src.glob("*.py")):
        scenes = {n: at for n, at in scenes_in(file).items() if not args.scene or n in args.scene}
        if not scenes:
            continue
        names = list(scenes)
        if not args.poster_only:
            base = [sys.executable, "-m", "manim", "render", f"-q{quality}", "--media_dir", str(MEDIA),
                    "--disable_caching", str(file), *names]
            subprocess.run(base, check=True)
        for name in names:
            video = MEDIA / "videos" / file.stem / res / f"{name}.mp4"
            if not video.exists():
                sys.exit(f"No rendered video for {name}: {video} (render without --poster-only first)")
            # The last frame, unless the scene sets POSTER_AT
            frame_at(video, scenes[name] if scenes[name] is not None else 1e9, out / f"{kebab(name)}.jpg")
            if not args.poster_only:
                copy_faststart(video, out / f"{kebab(name)}.mp4")
            print(f"  -> {name}: {out.relative_to(HERE.parent)}/{kebab(name)}.mp4 (+ .jpg poster"
                  f"{f' at {scenes[name]}s' if scenes[name] is not None else ', last frame'})")


if __name__ == "__main__":
    main()
