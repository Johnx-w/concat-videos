---
name: concat-videos
description: >-
  Concatenate short videos from one or more folders into output MP4s with ffmpeg
  (ignore images, normalize resolution). Use when the user asks to 拼接/合并视频,
  concat folder clips, stitch Douyin/TikTok downloads, or merge multiple video folders.
---

# Concat Videos

把文件夹里的短视频拼成一条（或每文件夹一条）MP4。忽略图片；分辨率不一致时先统一再拼。

## When to use

用户说「拼接视频」「合并这几个文件夹的视频」「每个文件夹出一个」等时，**先读本 skill，再跑脚本**，不要从零重写流程。

## Modes

| 用户说法 | mode | 结果 |
|---------|------|------|
| 每个文件夹各自拼一条 / 一个文件夹一个输出 | `per-folder` | N 个文件夹 → N 个 MP4 |
| 这几个文件夹拼成一个 / 合并输出 | `merge` | N 个文件夹 → 1 个 MP4 |

文件夹顺序：`merge` 时按用户给出的顺序；夹内文件按文件名排序。

## Prerequisites

需要 `ffmpeg` + `ffprobe` 在 PATH 中。

| OS | 安装 |
|----|------|
| Windows | `winget install --id Gyan.FFmpeg -e --accept-package-agreements` |
| macOS | `brew install ffmpeg` |
| Linux | `sudo apt install ffmpeg`（或发行版等价命令） |

装完后刷新 PATH（新开 shell，或重读 Machine/User Path）。

## Run the script

脚本路径（相对本 skill 根目录）：

```bash
python scripts/concat_videos.py --mode per-folder --folders "PATH1" "PATH2" --out-dir "OUT"
python scripts/concat_videos.py --mode merge --folders "PATH1" "PATH2" --out-dir "OUT" --name "可选文件名主干"
```

Windows 示例（注意含 `[]` 或中文的路径用引号）：

```powershell
python "$env:USERPROFILE\.cursor\skills\concat-videos\scripts\concat_videos.py" `
  --mode merge `
  --folders "D:\videos\A" "D:\videos\B" `
  --out-dir "D:\videos\拼接输出"
```

### Arguments

| 参数 | 说明 |
|------|------|
| `--mode` | `per-folder` 或 `merge`（必填） |
| `--folders` | 一个或多个输入文件夹（必填；merge 时顺序即成片顺序） |
| `--out-dir` | 输出目录；默认第一个文件夹的上级下的 `拼接输出` |
| `--name` | 仅 merge：输出文件名主干（默认用文件夹名用 `_` 连接） |
| `--width` / `--height` / `--fps` | 可选；默认 `1080` / `1920` / `30`（竖屏短视频） |

输出文件名形如：`文件夹名_拼接.mp4` 或 `A_B_拼接.mp4`。

## Agent workflow

1. 确认 mode（per-folder vs merge）和文件夹路径；用户未指定输出目录时用默认 `拼接输出`。
2. 确认 ffmpeg 可用；没有则按上表安装。
3. **执行** `scripts/concat_videos.py`（不要手写一次性拼接脚本，除非脚本缺失）。
4. 长任务放后台跑，用终端输出监控；完成后列出输出文件路径与大小。
5. 只处理视频扩展名；图片自动忽略。临时转码目录由脚本清理。

## Defaults (do not change unless user asks)

- 目标：`1080×1920`、`30fps`、`libx264` + `aac`
- 无音轨：补静音
- 缩放：等比缩小后居中 pad 黑边

横屏成片可传 `--width 1920 --height 1080`。

## Sharing

本目录可整夹推到 GitHub。安装方式见 [README.md](README.md)。
