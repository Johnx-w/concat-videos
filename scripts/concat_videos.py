#!/usr/bin/env python3
"""Concatenate short videos from folders with ffmpeg.

Modes:
  per-folder  Each input folder -> one output video
  merge       All folders (in given order) -> one output video

Ignores images. Normalizes to 1080x1920 @ 30fps H.264 + AAC.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".flv", ".ts", ".wmv"}
VF = (
    "scale=1080:1920:force_original_aspect_ratio=decrease,"
    "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,fps=30,format=yuv420p"
)


def which_or_die(name: str) -> str:
    path = shutil.which(name)
    if not path:
        print(
            f"ERROR: `{name}` not found on PATH.\n"
            "Install ffmpeg first:\n"
            "  Windows: winget install --id Gyan.FFmpeg -e\n"
            "  macOS:   brew install ffmpeg\n"
            "  Linux:   sudo apt install ffmpeg  (or equivalent)",
            file=sys.stderr,
        )
        sys.exit(1)
    return path


def list_videos(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise FileNotFoundError(f"Folder not found: {folder}")
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
    return sorted(files, key=lambda p: p.name.lower())


def has_audio(ffprobe: str, path: Path) -> bool:
    r = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "stream=codec_name",
            "-of",
            "csv=p=0",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return bool((r.stdout or "").strip())


def convert_clip(ffmpeg: str, ffprobe: str, src: Path, dst: Path) -> None:
    common = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-stats",
        "-i",
        str(src),
    ]
    encode = [
        "-vf",
        VF,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    if has_audio(ffprobe, src):
        cmd = common + encode
    else:
        cmd = (
            common
            + [
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=44100",
            ]
            + encode[:-1]
            + ["-shortest", encode[-1]]
        )
    print(f"  encode: {src.name}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg convert failed: {src}")


def concat_copy(ffmpeg: str, clips: list[Path], output: Path) -> None:
    list_file = output.with_suffix(".concat.txt")
    lines = []
    for clip in clips:
        # concat demuxer: escape single quotes
        escaped = clip.resolve().as_posix().replace("'", r"'\''")
        lines.append(f"file '{escaped}'")
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-stats",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(list_file),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(output),
        ]
        print(f"  concat -> {output}")
        r = subprocess.run(cmd)
        if r.returncode != 0:
            raise RuntimeError(f"ffmpeg concat failed: {output}")
    finally:
        if list_file.exists():
            list_file.unlink()


def safe_name(name: str) -> str:
    bad = '<>:"/\\|?*'
    out = "".join("_" if c in bad else c for c in name).strip().rstrip(".")
    return out or "output"


def build_one(ffmpeg: str, ffprobe: str, videos: list[Path], output: Path, work: Path) -> None:
    if not videos:
        print(f"SKIP (no videos): {output.name}")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    clips: list[Path] = []
    for i, src in enumerate(videos, 1):
        dst = work / f"clip_{i:03d}.mp4"
        print(f"[{i}/{len(videos)}] {src}")
        convert_clip(ffmpeg, ffprobe, src, dst)
        clips.append(dst)
    concat_copy(ffmpeg, clips, output)
    print(f"DONE: {output} ({output.stat().st_size / (1024 * 1024):.2f} MB)")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Concatenate folder videos with ffmpeg")
    p.add_argument(
        "--mode",
        choices=("per-folder", "merge"),
        required=True,
        help="per-folder: one output per folder; merge: one output from all folders",
    )
    p.add_argument(
        "--folders",
        nargs="+",
        required=True,
        help="Input folder paths (order matters for merge)",
    )
    p.add_argument(
        "--out-dir",
        default="",
        help="Output directory (default: <parent>/拼接输出 or first folder's parent)",
    )
    p.add_argument(
        "--name",
        default="",
        help="Output filename stem for merge mode (default: joined folder names)",
    )
    p.add_argument(
        "--width",
        type=int,
        default=1080,
        help="Target width (default 1080)",
    )
    p.add_argument(
        "--height",
        type=int,
        default=1920,
        help="Target height (default 1920)",
    )
    p.add_argument(
        "--fps",
        type=int,
        default=30,
        help="Target fps (default 30)",
    )
    return p.parse_args()


def main() -> int:
    global VF
    args = parse_args()
    ffmpeg = which_or_die("ffmpeg")
    ffprobe = which_or_die("ffprobe")

    VF = (
        f"scale={args.width}:{args.height}:force_original_aspect_ratio=decrease,"
        f"pad={args.width}:{args.height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"fps={args.fps},format=yuv420p"
    )

    folders = [Path(f) for f in args.folders]
    for folder in folders:
        if not folder.is_dir():
            print(f"ERROR: not a directory: {folder}", file=sys.stderr)
            return 1

    if args.out_dir:
        out_dir = Path(args.out_dir)
    else:
        out_dir = folders[0].parent / "拼接输出"
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="concat_videos_") as tmp:
        work_root = Path(tmp)

        if args.mode == "per-folder":
            for folder in folders:
                videos = list_videos(folder)
                out = out_dir / f"{safe_name(folder.name)}_拼接.mp4"
                print(f"\n===== per-folder: {folder.name} ({len(videos)} videos) =====")
                build_one(ffmpeg, ffprobe, videos, out, work_root / safe_name(folder.name))
        else:
            videos: list[Path] = []
            for folder in folders:
                videos.extend(list_videos(folder))
            stem = args.name.strip() or "_".join(safe_name(f.name) for f in folders)
            out = out_dir / f"{safe_name(stem)}_拼接.mp4"
            print(f"\n===== merge: {len(folders)} folders, {len(videos)} videos =====")
            build_one(ffmpeg, ffprobe, videos, out, work_root / "merge")

    print(f"\nALL DONE. Output dir: {out_dir}")
    for p in sorted(out_dir.glob("*.mp4")):
        print(f"  {p.name}  {p.stat().st_size / (1024 * 1024):.2f} MB")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        raise SystemExit(1)
