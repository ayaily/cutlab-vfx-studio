# CUTLAB // AI Video VFX Studio

A zero-cloud, local-first visual VFX & beat-sync studio built with **Python (`numpy` + stdlib HTTP server) + `ffmpeg`**, designed specifically to remove the "AI look" from AI-generated videos (Seedance, Kling, Muse, Runway, Sora, etc.) and finish them into crisp, beat-synced 1080p social-media edits for TikTok / Reels.

> 全本地运行的 AI 视频后期精修与风格化工作台：自动识别全片切镜点、实时拉帘对比原画与精修效果、12 套互不混搭的独立潮牌/电影/故障预设、无版权卡点节拍合成与一键 1080p 导出。

---

## Interface & Style Showcase / 界面与风格预览

### Web Studio Workspace (12 Independent Presets + Real-Time Split Curtain)
![CUTLAB Web Studio UI](docs/studio-ui.png)

### Style Presets Comparison (`RAW` · `GLITCH` · `FILM` · `PRISM` · `CYBER` · `B&W`)
![CUTLAB Preset Comparison](docs/presets-comparison.jpg)

---

## Features / 核心功能

- **Auto Hard-Cut Detection & Interactive Cut Timeline**: Automatically detects scene cuts via `ffmpeg` (`select='gt(scene, threshold)'`), displays clickable amber cut markers on the scrubber, and lets you manually add/remove cuts or adjust sensitivity.
- **Real-Time Before / After Split Curtain**: Drag the vertical split handle to compare raw vs. processed frames in ~100ms while adjusting sliders.
- **12 Independent, Non-Overlapping Style Presets**:
  - `GLITCH` 纯粹数字故障 — Razor-sharp horizontal slice tears, Datamosh pixel-stretch bars, codec blocks, RGB channel split, LCD scanlines, optional `REC` HUD.
  - `FILM` 电影胶片去AI — Subject-safe vertical corridor bokeh blur (keeps face & garment sharp while melting AI backgrounds), highlight halation, Kodak 35mm grain, Cool Slate LUT, beat zoom-punch.
  - `PRISM` 棱镜色散迷幻 — Sharp center subject with spectral rainbow optical refraction around outer edges.
  - `CYBER` 赛博酸性霓虹 — Cut-triggered electric cyan-emerald edge outlines, Acid Neon LUT, horizontal cut smear, RGB split.
  - `Y2K` 千禧 DV — Wide-angle barrel fisheye warp, mild prism fringing, MiniDV scanlines & `MINI-DV // 2002` HUD.
  - `SPEED` 极速动态卡点 — Heavy beat zoom-punch, cut-point horizontal speed smear, Obsidian Noir high-contrast strobe drops.
  - `B&W` 徕卡黑白高定 — High-contrast monochrome silver-gelatin grade + Tri-X grain + wing bokeh.
  - `2383` 柯达暖金电影 — Classic warm-gold highlights & teal shadows cinema print LUT + warm halation.
  - `CRT` 复古监视器 CRT — RGB vertical phosphor pixel triad grid, curved tube warp, thick scanlines, `CAM-04 // LIVE` HUD.
  - `VHS` 地下 VHS 母带 — Analog tracking jitter, warm vintage tape grade, grain & vignette.
  - `NOIR` 暗黑高反差 — Deep obsidian blacks, punchy zoom/flash cuts.
  - `RAW` 原画自定义 — Clean zero-effect starting canvas.
- **Granular Independent Modules**: Glitch, FX+, Cinema, and HUD sections each include a one-click reset (`清零`) button so styles never accidentally mix.
- **Built-In Royalty-Free Cut-Synced Beat Synth**: Synthesizes a 48 kHz stereo **120 BPM Trap** or **UK Drill** beat locked directly to your video's exact cut timestamps (mastered to `-14 LUFS`), or keeps original audio / uploads custom MP3/WAV / exports muted.
- **TikTok Safe-Zone Overlay**: One-click dashed overlay for TikTok right-side buttons & bottom caption zone.

---

## Quick Start / 快速启动

### Prerequisites
- Python 3.9+
- `ffmpeg` & `ffprobe` (`brew install ffmpeg` on macOS)
- `numpy` (`pip install -r requirements.txt`)

### Run Locally
```bash
pip install -r requirements.txt
python3 server.py
```
Then open **http://127.0.0.1:8765** in your browser (on macOS you can also double-click `start.command`).

Optional: drop sample `.mp4` / `.mov` clips into `./samples/` or set `CUTLAB_SAMPLES_DIR=/path/to/clips` before launching to expose quick-load sample videos in the UI.

---

## Project Structure
```text
├── engine.py         # Modular NumPy VFX pipeline, cut detection, and beat synthesizer
├── server.py         # Multi-threaded stdlib HTTP API with Range streaming & frame cache
├── static/
│   └── index.html    # Dark editorial 3-column Web Studio UI
├── start.command     # macOS one-click launcher
└── requirements.txt
```
