# concat-videos

Cursor Agent Skill：把一个或多个文件夹里的短视频拼成 MP4（忽略图片，自动统一分辨率）。

## Install

### 给自己用（Cursor）

把本仓库克隆到个人 skills 目录并命名为 `concat-videos`：

```bash
# Windows (PowerShell)
git clone <YOUR_REPO_URL> "$env:USERPROFILE\.cursor\skills\concat-videos"

# macOS / Linux
git clone <YOUR_REPO_URL> ~/.cursor/skills/concat-videos
```

或复制本文件夹到：

- Windows: `%USERPROFILE%\.cursor\skills\concat-videos`
- macOS/Linux: `~/.cursor/skills/concat-videos`

重启 Cursor 或新开 Agent 对话后即可用。说「拼接这些文件夹的视频」或 `@concat-videos` 即可触发。

### 依赖

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/)（需包含 `ffprobe`）

```bash
# Windows
winget install --id Gyan.FFmpeg -e --accept-package-agreements

# macOS
brew install ffmpeg

# Debian/Ubuntu
sudo apt install ffmpeg
```

## Usage (CLI)

```bash
# 每个文件夹各自一条
python scripts/concat_videos.py --mode per-folder \
  --folders "/path/to/A" "/path/to/B" \
  --out-dir "/path/to/out"

# 多个文件夹合并成一条（按参数顺序）
python scripts/concat_videos.py --mode merge \
  --folders "/path/to/A" "/path/to/B" \
  --out-dir "/path/to/out" \
  --name "A_B"
```

默认输出竖屏 `1080×1920 @ 30fps`。横屏可加：

```bash
python scripts/concat_videos.py --mode merge --folders A B --width 1920 --height 1080
```

## Usage (in Cursor)

对 Agent 说例如：

- 「把这四个文件夹各拼成一条视频」
- 「下面三个文件夹拼成一个输出，忽略图片」

Agent 会按 `SKILL.md` 调用本脚本。

## Layout

```
concat-videos/
├── SKILL.md                 # Cursor skill 说明（Agent 读这个）
├── README.md                # 人类安装 / 分享说明
└── scripts/
    └── concat_videos.py     # 实际拼接脚本
```

## License

MIT — 可随意 fork、改、分享。
