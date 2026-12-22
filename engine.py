"""
AI Video VFX Studio — Modular NumPy + FFmpeg VFX & Beat-Sync Engine (v2 — 12 Presets).
Zero external Python dependencies beyond numpy + standard library + ffmpeg/ffprobe.
"""
import json
import math
import os
import subprocess
import time
import wave
from typing import Dict, List, Optional, Tuple

import numpy as np

FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
if not os.path.exists(FFMPEG):
    FFMPEG = "ffmpeg"
if not os.path.exists(FFPROBE):
    FFPROBE = "ffprobe"

BASE_ZERO_PARAMS: Dict = {
    "slice_intensity": 0,
    "rgb_split": 0,
    "datamosh": 0,
    "scanlines": 0,
    "glitch_scope": "cuts_and_beats",
    "wing_bokeh": 0,
    "halation": 0,
    "film_grain": 0,
    "vignette": 0,
    "zoom_punch": 0,
    "color_grade": "none",
    "barrel_distort": 0,
    "prism_radial": 0,
    "edge_neon": 0,
    "motion_smear": 0,
    "crt_phosphor": 0,
    "hud_overlay": False,
    "hud_label": "SYD // RAW 24FPS",
    "endcard_clean": True,
}


def _preset(**overrides) -> Dict:
    p = dict(BASE_ZERO_PARAMS)
    p.update(overrides)
    return p


# 12 genuinely distinct, non-overlapping presets
PRESETS: Dict[str, Dict] = {
    "pure_glitch": {
        "label": "纯粹数字故障",
        "tag": "GLITCH",
        "color": "#38BDF8",
        "desc": "零虚化零颗粒，保留原画锐度；卡点横切撕裂 + Datamosh 拉丝 + RGB 三色分离 + 取景框",
        "params": _preset(
            slice_intensity=72,
            rgb_split=18,
            datamosh=55,
            scanlines=35,
            glitch_scope="cuts_and_beats",
            hud_overlay=True,
            hud_label="SYD // RAW 24FPS",
        ),
    },
    "cinema_film": {
        "label": "电影胶片去AI",
        "tag": "FILM",
        "color": "#22E58B",
        "desc": "竖向中轴保护虚化弱化AI背景 + 高光光晕 + 柯达35mm颗粒 + 冷灰电影调色 + 卡点微缩放",
        "params": _preset(
            rgb_split=6,
            glitch_scope="cuts_only",
            wing_bokeh=82,
            halation=58,
            film_grain=62,
            vignette=55,
            zoom_punch=65,
            color_grade="cool_slate",
        ),
    },
    "prism_vapor": {
        "label": "棱镜色散迷幻",
        "tag": "PRISM",
        "color": "#C084FC",
        "desc": "中心人脸与球衣100%锐利，四周背景强光学三棱镜彩虹色散 + 柔和光晕，高级MV潮牌质感",
        "params": _preset(
            prism_radial=82,
            halation=52,
            wing_bokeh=42,
            vignette=35,
            zoom_punch=55,
            color_grade="cool_slate",
        ),
    },
    "acid_cyber": {
        "label": "赛博酸性霓虹",
        "tag": "CYBER",
        "color": "#00F5D4",
        "desc": "切镜爆发荧光青绿边缘霓虹描边 + 暗靛赛博调色 + 强RGB错位 + 横向拉丝冲击",
        "params": _preset(
            slice_intensity=45,
            rgb_split=16,
            datamosh=30,
            glitch_scope="cuts_and_beats",
            edge_neon=78,
            motion_smear=50,
            zoom_punch=70,
            color_grade="acid_neon",
            hud_overlay=True,
            hud_label="CYBER // NODE 09",
        ),
    },
    "y2k_camcorder": {
        "label": "Y2K 千禧DV",
        "tag": "Y2K",
        "color": "#F472B6",
        "desc": "复古广角鱼眼桶形畸变 + 轻度棱镜边缘溢色 + MiniDV 扫描线与千禧日期取景框",
        "params": _preset(
            barrel_distort=68,
            prism_radial=38,
            scanlines=42,
            film_grain=38,
            halation=35,
            vignette=48,
            color_grade="cool_slate",
            hud_overlay=True,
            hud_label="MINI-DV // 2002",
        ),
    },
    "kinetic_flash": {
        "label": "极速动态卡点",
        "tag": "SPEED",
        "color": "#FBBF24",
        "desc": "无花哨叠加，专注极致节奏感：强卡点缩放冲击 + 切镜横向动态速度模糊 + 高对比闪白",
        "params": _preset(
            rgb_split=10,
            glitch_scope="cuts_only",
            motion_smear=88,
            zoom_punch=92,
            vignette=38,
            color_grade="obsidian_noir",
        ),
    },
    "bw_editorial": {
        "label": "徕卡黑白高定",
        "tag": "B&W",
        "color": "#E2E8F0",
        "desc": "高反差银盐黑白胶片彻底消除AI色彩违和感，搭配人物保护虚化与细腻 Tri-X 颗粒",
        "params": _preset(
            wing_bokeh=68,
            halation=42,
            film_grain=56,
            vignette=58,
            zoom_punch=48,
            color_grade="silver_bw",
        ),
    },
    "kodak_gold": {
        "label": "柯达暖金电影",
        "tag": "2383",
        "color": "#FB923C",
        "desc": "经典 Kodak 2383 暖金高光 + 青蓝暗部电影印片色调，搭配柔和柔光光晕与35mm颗粒",
        "params": _preset(
            wing_bokeh=62,
            halation=64,
            film_grain=52,
            vignette=44,
            zoom_punch=45,
            color_grade="kodak_2383",
        ),
    },
    "crt_monitor": {
        "label": "复古监视器CRT",
        "tag": "CRT",
        "color": "#34D399",
        "desc": "真实RGB荧光粉像素网格 + 曲面显像管畸变 + 粗扫描线 + 监视器冷青色与机位通道标",
        "params": _preset(
            crt_phosphor=80,
            barrel_distort=45,
            scanlines=76,
            rgb_split=8,
            glitch_scope="cuts_and_beats",
            vignette=72,
            color_grade="crt_teal",
            hud_overlay=True,
            hud_label="CAM-04 // LIVE",
        ),
    },
    "vhs_underground": {
        "label": "地下VHS母带",
        "tag": "VHS",
        "color": "#A78BFA",
        "desc": "复古模拟磁带持续微抖动 + 扫描线 + 怀旧胶片色 + 较重颗粒与地下磁带取景框",
        "params": _preset(
            slice_intensity=28,
            rgb_split=10,
            datamosh=15,
            scanlines=65,
            glitch_scope="continuous",
            wing_bokeh=25,
            halation=38,
            film_grain=75,
            vignette=62,
            zoom_punch=25,
            color_grade="warm_vintage",
            hud_overlay=True,
            hud_label="TAPE 01 // SP",
        ),
    },
    "noir_streetwear": {
        "label": "暗黑高反差",
        "tag": "NOIR",
        "color": "#94A3B8",
        "desc": "深黑曜石高对比 + 冷钢暗部 + 强卡点缩放闪白冲击 + 干净锐利服装呈现",
        "params": _preset(
            rgb_split=8,
            glitch_scope="cuts_only",
            wing_bokeh=45,
            halation=35,
            film_grain=24,
            vignette=62,
            zoom_punch=85,
            color_grade="obsidian_noir",
        ),
    },
    "clean_custom": {
        "label": "原画自定义",
        "tag": "RAW",
        "color": "#64748B",
        "desc": "零特效纯净起点，可在右侧自由勾选并组合任意单项特效参数",
        "params": _preset(),
    },
}

FONT_5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "/": ["00001", "00010", "00010", "00100", "01000", "01000", "10000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
}


def probe_video(path: str) -> Dict:
    cmd = [
        FFPROBE, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path,
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    vstream = next((s for s in data["streams"] if s.get("codec_type") == "video"), None)
    astream = next((s for s in data["streams"] if s.get("codec_type") == "audio"), None)
    if not vstream:
        raise ValueError("No video stream found")
    w = int(vstream["width"])
    h = int(vstream["height"])
    fps_str = vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "24/1"
    num, den = fps_str.split("/")
    fps = round(float(num) / max(float(den), 1.0), 3)
    if fps <= 1 or fps > 120:
        fps = 24.0
    duration = float(data["format"].get("duration") or vstream.get("duration") or 0.0)
    total_frames = max(1, int(round(duration * fps)))
    return {
        "width": w,
        "height": h,
        "fps": fps,
        "duration": round(duration, 3),
        "total_frames": total_frames,
        "has_audio": astream is not None,
        "size_bytes": os.path.getsize(path),
    }


def detect_cuts(path: str, threshold: float = 0.28, fps: float = 24.0, total_frames: int = 240) -> List[int]:
    cmd = [
        FFMPEG, "-v", "info", "-i", path,
        "-vf", f"select='gt(scene,{threshold:.3f})',showinfo",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    cuts = [0]
    for line in proc.stderr.splitlines():
        if "pts_time:" in line:
            for tok in line.split():
                if tok.startswith("pts_time:"):
                    try:
                        t = float(tok.split(":")[1])
                        f = int(round(t * fps))
                        if 4 <= f < total_frames - 2:
                            if not cuts or (f - cuts[-1]) >= 4:
                                cuts.append(f)
                    except ValueError:
                        pass
    return sorted(set(cuts))


class FrameMasks:
    """Cached resolution-dependent coordinate grids & optical masks."""
    _cache: Dict[Tuple[int, int], "FrameMasks"] = {}

    @classmethod
    def get(cls, w: int, h: int) -> "FrameMasks":
        key = (w, h)
        if key not in cls._cache:
            cls._cache[key] = cls(w, h)
        return cls._cache[key]

    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        self.xx = xx
        self.yy = yy
        self.nx = (xx - w * 0.5) / (w * 0.5)
        self.ny = (yy - h * 0.5) / (h * 0.5)
        self.r2 = self.nx * self.nx + self.ny * self.ny

        # Vertical subject-safe corridor: keeps head, face, torso, jersey 100% sharp
        wing = np.clip((np.abs(self.nx) - 0.34) / 0.52, 0.0, 1.0)
        head_protect = np.exp(-((self.nx / 0.38) ** 2 + ((self.ny + 0.62) / 0.36) ** 2))
        bm = np.clip(wing * (1.0 - 0.86 * head_protect), 0.0, 1.0)
        self.bokeh = (bm * bm * (3.0 - 2.0 * bm))[:, :, None]

        dist_vig = np.sqrt((self.nx * 0.90) ** 2 + (self.ny * 0.80) ** 2)
        self.vig_falloff = (np.clip((dist_vig - 0.52) / 0.92, 0.0, 1.0) ** 1.7)[:, :, None]

        # Crisp 3px scanlines
        self.scanline_row = (((np.arange(h) % 3) == 0).astype(np.float32))[:, None, None]

        # CRT RGB vertical phosphor triad mask (R, G, B repeating columns)
        col_mod = np.arange(w) % 3
        triad = np.full((1, w, 3), 0.68, dtype=np.float32)
        triad[0, col_mod == 0, 0] = 1.18
        triad[0, col_mod == 1, 1] = 1.18
        triad[0, col_mod == 2, 2] = 1.18
        self.crt_triad = triad


def _box_blur_2d(img: np.ndarray, rx: int, ry: int) -> np.ndarray:
    if rx > 0:
        pad = np.pad(img, ((0, 0), (rx, rx), (0, 0)), mode="edge")
        cs = np.cumsum(pad, axis=1, dtype=np.float32)
        cs = np.concatenate([np.zeros((img.shape[0], 1, img.shape[2]), dtype=np.float32), cs], axis=1)
        out = (cs[:, 2 * rx + 1 :, :] - cs[:, : -(2 * rx + 1), :]) / (2 * rx + 1)
    else:
        out = img
    if ry > 0:
        pad = np.pad(out, ((ry, ry), (0, 0), (0, 0)), mode="edge")
        cs = np.cumsum(pad, axis=0, dtype=np.float32)
        cs = np.concatenate([np.zeros((1, img.shape[1], img.shape[2]), dtype=np.float32), cs], axis=0)
        out = (cs[2 * ry + 1 :, :, :] - cs[: -(2 * ry + 1), :, :]) / (2 * ry + 1)
    return out


def _fast_blur(img: np.ndarray, rx: int, ry: Optional[int] = None, passes: int = 2) -> np.ndarray:
    if ry is None:
        ry = rx
    small = img[::2, ::2, :]
    rx2 = max(1, rx // 2) if rx > 0 else 0
    ry2 = max(1, ry // 2) if ry > 0 else 0
    b = small
    for _ in range(passes):
        b = _box_blur_2d(b, rx2, ry2)
    return np.repeat(np.repeat(b, 2, axis=0), 2, axis=1)[: img.shape[0], : img.shape[1], :]


def _zoom_shift(img: np.ndarray, zoom: float, dx: float = 0.0, dy: float = 0.0) -> np.ndarray:
    if abs(zoom - 1.0) < 1e-4 and abs(dx) < 0.25 and abs(dy) < 0.25:
        return img
    h, w, _ = img.shape
    cy, cx = h * 0.5, w * 0.5
    ys = np.clip((np.arange(h, dtype=np.float32) - cy) / zoom + cy - dy, 0, h - 1.001)
    xs = np.clip((np.arange(w, dtype=np.float32) - cx) / zoom + cx - dx, 0, w - 1.001)
    y0 = ys.astype(np.int32)
    x0 = xs.astype(np.int32)
    wy = (ys - y0)[:, None, None]
    wx = (xs - x0)[None, :, None]
    top = img[y0][:, x0] * (1.0 - wx) + img[y0][:, x0 + 1] * wx
    bot = img[y0 + 1][:, x0] * (1.0 - wx) + img[y0 + 1][:, x0 + 1] * wx
    return top * (1.0 - wy) + bot * wy


def _barrel_warp(img: np.ndarray, masks: FrameMasks, strength: float) -> np.ndarray:
    """Fast vectorized Y2K fisheye / CRT curved glass barrel distortion."""
    h, w, _ = img.shape
    k = 0.28 * strength
    # Slight zoom-in so curved edges stay filled cleanly without black borders
    scale_fill = 1.0 / (1.0 + k * 0.65)
    factor = (1.0 + k * masks.r2) * scale_fill
    sx = np.clip((masks.nx * factor * 0.5 + 0.5) * (w - 1), 0, w - 1.001)
    sy = np.clip((masks.ny * factor * 0.5 + 0.5) * (h - 1), 0, h - 1.001)
    x0 = sx.astype(np.int32)
    y0 = sy.astype(np.int32)
    return img[y0, x0]


def _radial_prism(img: np.ndarray, masks: FrameMasks, strength: float) -> np.ndarray:
    """Center stays 100% razor sharp (face & jersey), outer edges refract into spectral RGB prism."""
    h, w, _ = img.shape
    # Red expands slightly outward, Blue contracts slightly inward proportional to r^2
    shift_r = 0.042 * strength
    shift_b = -0.042 * strength
    out = np.empty_like(img)
    out[:, :, 1] = img[:, :, 1]

    for ch, s in ((0, shift_r), (2, shift_b)):
        fac = 1.0 - s * np.clip(masks.r2 - 0.14, 0.0, 2.0)
        sx = np.clip((masks.nx * fac * 0.5 + 0.5) * (w - 1), 0, w - 1).astype(np.int32)
        sy = np.clip((masks.ny * fac * 0.5 + 0.5) * (h - 1), 0, h - 1).astype(np.int32)
        out[:, :, ch] = img[sy, sx, ch]
    return out


def _rgb_split(img: np.ndarray, shift_px: int) -> np.ndarray:
    if shift_px <= 0:
        return img
    out = np.empty_like(img)
    out[:, :, 0] = np.roll(img[:, :, 0], shift_px, axis=1)
    out[:, :, 1] = img[:, :, 1]
    out[:, :, 2] = np.roll(img[:, :, 2], -shift_px, axis=1)
    return out


def _draw_text(img: np.ndarray, text: str, x0: int, y0: int, scale: int = 3, color=(0.94, 0.98, 1.0), alpha=0.65):
    h, w, _ = img.shape
    cx = x0
    for ch in text:
        glyph = FONT_5X7.get(ch.upper(), FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    ys = y0 + ry * scale
                    xs = cx + rx * scale
                    ye = min(h, ys + scale)
                    xe = min(w, xs + scale)
                    if ys >= 0 and xs >= 0 and ys < ye and xs < xe:
                        for c in range(3):
                            img[ys:ye, xs:xe, c] = img[ys:ye, xs:xe, c] * (1.0 - alpha) + color[c] * alpha
        cx += 6 * scale


def _draw_hud(img: np.ndarray, fidx: int, fps: float, label: str, jx: int = 0):
    h, w, _ = img.shape
    sc = max(2, int(round(w / 280.0)))
    m = max(24, int(round(w * 0.05)))
    blen = max(18, int(round(w * 0.036)))
    t = max(2, sc // 2)
    col = np.array([0.92, 0.97, 1.0], dtype=np.float32)

    def rect(y1, y2, x1, x2, c=col, al=0.48):
        y1, y2 = max(0, y1), min(h, y2)
        x1, x2 = max(0, x1), min(w, x2)
        if y2 > y1 and x2 > x1:
            img[y1:y2, x1:x2] = img[y1:y2, x1:x2] * (1.0 - al) + c * al

    rect(m, m + t, m + jx, m + blen + jx)
    rect(m, m + blen, m + jx, m + t + jx)
    rect(m, m + t, w - m - blen + jx, w - m + jx)
    rect(m, m + blen, w - m - t + jx, w - m + jx)
    rect(h - m - t, h - m, m + jx, m + blen + jx)
    rect(h - m - blen, h - m, m + jx, m + t + jx)
    rect(h - m - t, h - m, w - m - blen + jx, w - m + jx)
    rect(h - m - blen, h - m, w - m - t + jx, w - m + jx)

    fps_i = max(1, int(round(fps)))
    if (fidx // max(1, fps_i // 2)) % 2 == 0:
        dot = sc * 4
        rect(m + sc * 5, m + sc * 5 + dot, m + sc * 5 + jx, m + sc * 5 + dot + jx,
             c=np.array([1.0, 0.14, 0.22], dtype=np.float32), al=0.85)
    _draw_text(img, "REC", m + sc * 12 + jx, m + sc * 3 + 2, scale=sc, alpha=0.65)
    tc = f"00:00:{fidx // fps_i:02d}:{fidx % fps_i:02d}"
    tc_w = len(tc) * 6 * sc
    _draw_text(img, tc, w - m - tc_w - sc * 4 + jx, m + sc * 3 + 2, scale=sc, alpha=0.60)
    if label:
        sub_sc = max(2, sc - 1)
        _draw_text(img, label[:22], m + sc * 5 + jx, h - m - sub_sc * 11, scale=sub_sc, alpha=0.52)


def process_frame(
    frame_u8: np.ndarray,
    fidx: int,
    cuts: List[int],
    params: Dict,
    fps: float = 24.0,
    total_frames: int = 273,
) -> np.ndarray:
    """Pure deterministic per-frame VFX processor (identical for live preview & full render)."""
    h, w, _ = frame_u8.shape
    scale_k = w / 1080.0
    masks = FrameMasks.get(w, h)
    rng = np.random.default_rng(10007 + fidx * 97)

    img = frame_u8.astype(np.float32) * (1.0 / 255.0)

    cuts_sorted = sorted(set(cuts)) if cuts else [0]
    last_cut = 0
    for c in cuts_sorted:
        if c <= fidx:
            last_cut = c
        else:
            break
    d = fidx - last_cut
    next_is_cut = (fidx + 1) in cuts_sorted and (fidx + 1) > 0
    is_final_segment = len(cuts_sorted) >= 2 and last_cut == cuts_sorted[-1] and last_cut > 0
    is_big_drop = last_cut > 0 and (
        last_cut == cuts_sorted[-1]
        or (len(cuts_sorted) >= 6 and last_cut in {cuts_sorted[len(cuts_sorted) // 3], cuts_sorted[(2 * len(cuts_sorted)) // 3]})
    )

    slice_val = float(params.get("slice_intensity", 0)) / 100.0
    rgb_px_max = float(params.get("rgb_split", 0)) * scale_k
    datamosh_val = float(params.get("datamosh", 0)) / 100.0
    scan_val = float(params.get("scanlines", 0)) / 100.0
    glitch_scope = str(params.get("glitch_scope", "cuts_and_beats"))

    bokeh_val = float(params.get("wing_bokeh", 0)) / 100.0
    halation_val = float(params.get("halation", 0)) / 100.0
    grain_val = float(params.get("film_grain", 0)) / 100.0
    vig_val = float(params.get("vignette", 0)) / 100.0
    punch_val = float(params.get("zoom_punch", 0)) / 100.0
    grade = str(params.get("color_grade", "none"))

    barrel_val = float(params.get("barrel_distort", 0)) / 100.0
    prism_val = float(params.get("prism_radial", 0)) / 100.0
    neon_val = float(params.get("edge_neon", 0)) / 100.0
    smear_val = float(params.get("motion_smear", 0)) / 100.0
    crt_val = float(params.get("crt_phosphor", 0)) / 100.0

    hud_on = bool(params.get("hud_overlay", False))
    hud_label = str(params.get("hud_label", "SYD // RAW 24FPS"))
    endcard_clean = bool(params.get("endcard_clean", True))
    hud_jx = 0

    # 1. Y2K Fisheye / CRT Curved Barrel Warp
    if barrel_val > 0.01 and not (endcard_clean and is_final_segment):
        img = _barrel_warp(img, masks, barrel_val)

    # 2. Beat-synced kinetic zoom punch
    if punch_val > 0.01:
        zoom = 1.0
        dx, dy = 0.0, 0.0
        if last_cut > 0 and d < 6:
            t_dec = (1.0 - d / 6.0) ** 2.2
            zoom = 1.0 + (0.075 if is_final_segment else 0.055) * punch_val * t_dec
            if d == 0 and not is_final_segment:
                dx = (6.0 if last_cut % 2 == 0 else -6.0) * scale_k * punch_val
                dy = -2.2 * scale_k * punch_val
        elif not is_final_segment:
            zoom = 1.0 + 0.010 * punch_val
            dx = 2.0 * scale_k * punch_val * math.sin(fidx * 0.19)
            dy = 1.4 * scale_k * punch_val * math.cos(fidx * 0.13)
        img = _zoom_shift(img, zoom, dx, dy)

    # 3. Cut-point horizontal kinetic speed-smear burst (for Speed / Cyber presets!)
    if smear_val > 0.01 and last_cut > 0 and d in (0, 1):
        rx_smear = max(6, int(round((38 if d == 0 else 16) * scale_k * smear_val)))
        smeared = _fast_blur(img, rx=rx_smear, ry=0, passes=1)
        amt = (0.72 if d == 0 else 0.35) * smear_val
        img = img * (1.0 - amt) + smeared * amt

    # 4. Subject-safe vertical corridor wing bokeh
    if bokeh_val > 0.01 and not (endcard_clean and is_final_segment):
        r_px = max(4, int(round(20 * scale_k * (0.4 + 0.6 * bokeh_val))))
        blurred = _fast_blur(img, r_px, r_px, passes=2)
        m_w = masks.bokeh * (0.90 * bokeh_val)
        img = img * (1.0 - m_w) + blurred * m_w

    # 5. Radial Prism Spectral Dispersion (center sharp, edges split into prism colors!)
    if prism_val > 0.01 and not (endcard_clean and is_final_segment):
        pulse = 1.35 if (last_cut > 0 and d <= 1) else 1.0
        img = _radial_prism(img, masks, prism_val * pulse)

    # 6. Optical highlight halation bloom
    if halation_val > 0.01:
        luma = 0.2126 * img[:, :, 0] + 0.7152 * img[:, :, 1] + 0.0722 * img[:, :, 2]
        hi = np.clip((luma - 0.66) / 0.34, 0.0, 1.0)[:, :, None]
        r_hi = max(6, int(round(28 * scale_k)))
        halo = _fast_blur(img * (hi ** 1.45), r_hi, r_hi, passes=2)
        if grade == "kodak_2383":
            halo[:, :, 0] *= 1.12
            halo[:, :, 1] *= 1.02
            halo[:, :, 2] *= 0.86
        else:
            halo[:, :, 2] *= 1.06
        img = 1.0 - (1.0 - img) * (1.0 - np.clip(halo * (0.42 * halation_val), 0.0, 0.6))

    # 7. Digital Glitch Module
    glitch_energy = 0.0
    if last_cut > 0 and d == 0:
        glitch_energy = 1.0 if is_big_drop else 0.78
    elif last_cut > 0 and d == 1:
        glitch_energy = 0.50
    elif last_cut > 0 and d == 2:
        glitch_energy = 0.22
    elif next_is_cut:
        glitch_energy = 0.42
    elif is_final_segment and fidx in (total_frames - 10, total_frames - 9):
        glitch_energy = 0.60
    elif glitch_scope == "cuts_and_beats" and not is_final_segment and (fidx % 23 == 11):
        glitch_energy = 0.35
    elif glitch_scope == "continuous" and not is_final_segment:
        glitch_energy = 0.32 if (fidx % 3 == 0) else 0.14

    if glitch_energy > 0.01:
        if slice_val > 0.01:
            n_slices = max(1, int(round((14 * slice_val) * glitch_energy)))
            max_shift = max(6, int(round(92 * scale_k * slice_val * glitch_energy)))
            out = img.copy()
            for _ in range(n_slices):
                bh = int(rng.integers(max(4, int(10 * scale_k)), max(12, int(105 * scale_k))))
                y0 = int(rng.integers(0, max(1, h - bh)))
                y1 = min(h, y0 + bh)
                shift = int(rng.integers(-max_shift, max_shift + 1))
                if abs(shift) < 4:
                    shift = max_shift if shift >= 0 else -max_shift
                mode = rng.random()
                if mode < 0.42:
                    ch = int(rng.choice([0, 2]))
                    out[y0:y1, :, ch] = np.roll(out[y0:y1, :, ch], shift, axis=1)
                elif mode < 0.82:
                    out[y0:y1] = np.roll(out[y0:y1], shift, axis=1)
                else:
                    out[y0:y1] = np.roll(out[y0:y1], shift, axis=1)
                    out[y0:y1, :, 0] *= 0.68
                    out[y0:y1, :, 2] = np.clip(out[y0:y1, :, 2] * 1.24, 0.0, 1.0)
            img = out

        if datamosh_val > 0.01 and glitch_energy >= 0.30:
            n_bars = max(1, int(round(5 * datamosh_val * glitch_energy)))
            for _ in range(n_bars):
                bh = max(3, int(rng.integers(max(3, int(6 * scale_k)), max(8, int(34 * scale_k)))))
                y0 = int(rng.integers(0, max(1, h - bh)))
                x_src = int(rng.integers(int(w * 0.08), max(int(w * 0.12), int(w * 0.72))))
                bw = int(rng.integers(int(w * 0.14), max(int(w * 0.18), min(int(w * 0.62), w - x_src))))
                img[y0 : y0 + bh, x_src : x_src + bw, :] = img[y0 : y0 + bh, x_src : x_src + 1, :]

            n_blocks = max(0, int(round(5 * datamosh_val * glitch_energy)))
            for _ in range(n_blocks):
                bh = max(6, int(rng.integers(max(6, int(14 * scale_k)), max(14, int(52 * scale_k)))))
                bw = max(16, int(rng.integers(max(16, int(44 * scale_k)), max(48, int(210 * scale_k)))))
                y0 = int(rng.integers(0, max(1, h - bh)))
                x0 = int(rng.integers(0, max(1, w - bw)))
                ys = int(rng.integers(0, max(1, h - bh)))
                xs = int(rng.integers(0, max(1, w - bw)))
                patch = img[ys : ys + bh, xs : xs + bw].copy()
                if rng.random() < 0.5:
                    patch = patch[:, :, [2, 1, 0]]
                img[y0 : y0 + bh, x0 : x0 + bw] = patch

        if rgb_px_max >= 1.0:
            sp = int(round(rgb_px_max * glitch_energy * (1.25 if is_big_drop and d == 0 else 1.0)))
            img = _rgb_split(img, sp)
            if d == 0:
                hud_jx = int((14 if last_cut % 2 == 0 else -14) * scale_k)

    # 8. Cyber Neon Wireframe Edge Glow (pops strongly on cuts, subtle electric contour steady!)
    if neon_val > 0.01 and not (endcard_clean and is_final_segment):
        luma_e = 0.299 * img[:, :, 0] + 0.587 * img[:, :, 1] + 0.114 * img[:, :, 2]
        gx = np.abs(luma_e[:, 1:] - luma_e[:, :-1])
        gy = np.abs(luma_e[1:, :] - luma_e[:-1, :])
        edges = np.zeros_like(luma_e)
        edges[:, :-1] += gx
        edges[:-1, :] += gy
        edges = np.clip((edges - 0.06) * 4.5, 0.0, 1.0)
        neon_pulse = 1.0 if (last_cut > 0 and d <= 1) else 0.35
        ns = neon_val * neon_pulse * 0.85
        # Electric cyan-emerald neon glow
        img[:, :, 0] = np.clip(img[:, :, 0] + edges * ns * 0.12, 0.0, 1.0)
        img[:, :, 1] = np.clip(img[:, :, 1] + edges * ns * 0.95, 0.0, 1.0)
        img[:, :, 2] = np.clip(img[:, :, 2] + edges * ns * 0.88, 0.0, 1.0)

    # 9. Color Grading (7 independent cinema/streetwear LUTs)
    if grade != "none":
        img = np.clip(img, 0.0, 1.0)
        luma = 0.2126 * img[:, :, 0] + 0.7152 * img[:, :, 1] + 0.0722 * img[:, :, 2]
        shadow_w = np.clip(1.0 - luma * 1.45, 0.0, 1.0)
        hi_w = np.clip((luma - 0.45) / 0.55, 0.0, 1.0)
        if grade == "cool_slate":
            img = 0.028 + 0.950 * (img * img * (3.0 - 2.0 * img) * 0.28 + img * 0.72)
            img[:, :, 0] -= 0.015 * shadow_w
            img[:, :, 1] += 0.004 * shadow_w
            img[:, :, 2] += 0.024 * shadow_w
        elif grade == "obsidian_noir":
            img = 0.010 + 0.980 * (img * img * (3.0 - 2.0 * img) * 0.52 + img * 0.48)
            img[:, :, 0] -= 0.020 * shadow_w
            img[:, :, 2] += 0.028 * shadow_w
            gray = (0.299 * img[:, :, 0] + 0.587 * img[:, :, 1] + 0.114 * img[:, :, 2])[:, :, None]
            img = img * 0.86 + gray * 0.14
        elif grade == "warm_vintage":
            img = 0.042 + 0.915 * (img * img * (3.0 - 2.0 * img) * 0.22 + img * 0.78)
            img[:, :, 0] += 0.024 * (1.0 - shadow_w * 0.5)
            img[:, :, 1] += 0.008 * (1.0 - shadow_w * 0.5)
            img[:, :, 2] -= 0.018 * (1.0 - shadow_w)
            img[:, :, 2] += 0.016 * shadow_w
        elif grade == "silver_bw":
            # High-contrast Leica Tri-X monochrome silver-gelatin print
            bw = 0.28 * img[:, :, 0] + 0.62 * img[:, :, 1] + 0.10 * img[:, :, 2]
            bw = 0.022 + 0.962 * (bw * bw * (3.0 - 2.0 * bw) * 0.56 + bw * 0.44)
            img[:, :, 0] = bw * 0.985
            img[:, :, 1] = bw * 0.995
            img[:, :, 2] = bw * 1.015
        elif grade == "kodak_2383":
            # Iconic warm gold highlights + teal-slate cinema shadows
            img = 0.026 + 0.952 * (img * img * (3.0 - 2.0 * img) * 0.34 + img * 0.66)
            img[:, :, 0] += 0.045 * hi_w - 0.022 * shadow_w
            img[:, :, 1] += 0.018 * hi_w + 0.006 * shadow_w
            img[:, :, 2] -= 0.032 * hi_w + 0.024 * shadow_w * (-1.0)
        elif grade == "acid_neon":
            # Deep indigo-obsidian shadows + electric cyan/emerald pop
            img = 0.012 + 0.975 * (img * img * (3.0 - 2.0 * img) * 0.48 + img * 0.52)
            img[:, :, 0] -= 0.032 * shadow_w
            img[:, :, 1] += 0.018 * (1.0 - shadow_w * 0.4)
            img[:, :, 2] += 0.055 * shadow_w + 0.025 * hi_w
        elif grade == "crt_teal":
            # Backstage CCTV / CRT monitor cool phosphor teal-green tint
            img = 0.025 + 0.945 * (img * img * (3.0 - 2.0 * img) * 0.35 + img * 0.65)
            img[:, :, 0] *= 0.86
            img[:, :, 1] = np.clip(img[:, :, 1] * 1.06 + 0.015 * shadow_w, 0.0, 1.0)
            img[:, :, 2] = np.clip(img[:, :, 2] * 1.05 + 0.022 * shadow_w, 0.0, 1.0)

    # 10. Beat Flash on major drops
    if (punch_val > 0.35 or slice_val > 0.45 or smear_val > 0.50) and is_big_drop:
        if next_is_cut:
            img *= 0.66
        elif d == 0:
            fl = 0.26 if is_final_segment else 0.18
            img = img + fl * (1.0 - img * 0.55)

    # 11. Cinema Vignette
    if vig_val > 0.01:
        img *= (1.0 - 0.58 * vig_val * masks.vig_falloff)

    # 12. CRT RGB Phosphor Pixel Triad Grid
    if crt_val > 0.01:
        img = img * (1.0 - 0.52 * crt_val) + (img * masks.crt_triad) * (0.52 * crt_val)

    # 13. Scanlines
    if scan_val > 0.01:
        img *= (1.0 - (0.18 * scan_val) * masks.scanline_row)

    # 14. Kodak 35mm Organic Film Grain
    if grain_val > 0.01:
        gh, gw = max(2, h // 2), max(2, w // 2)
        g_half = rng.normal(0.0, 0.042 * grain_val, (gh, gw, 1)).astype(np.float32)
        g_full = np.repeat(np.repeat(g_half, 2, axis=0), 2, axis=1)[:h, :w, :]
        gw_mask = 0.58 + 0.62 * masks.bokeh if bokeh_val > 0.1 else 0.78
        img += g_full * gw_mask

    # 15. Minimalist Camcorder HUD
    if hud_on and not (endcard_clean and is_final_segment):
        _draw_hud(img, fidx, fps, hud_label, jx=hud_jx)

    return np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)


def extract_frame_rgb(video_path: str, fidx: int, target_w: int, target_h: int, fps: float) -> np.ndarray:
    ts = max(0.0, fidx / max(fps, 1.0))
    cmd = [
        FFMPEG, "-v", "error", "-ss", f"{ts:.4f}", "-i", video_path,
        "-frames:v", "1", "-vf", f"scale={target_w}:{target_h}:flags=lanczos",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    raw = subprocess.check_output(cmd)
    expected = target_w * target_h * 3
    if len(raw) < expected:
        raise RuntimeError(f"Could not decode frame {fidx} at t={ts:.3f}s")
    return np.frombuffer(raw[:expected], dtype=np.uint8).reshape((target_h, target_w, 3))


def encode_rgb_to_jpeg(rgb: np.ndarray, quality: int = 4) -> bytes:
    h, w, _ = rgb.shape
    cmd = [
        FFMPEG, "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1",
        "-q:v", str(quality), "-f", "image2", "-vcodec", "mjpeg", "-",
    ]
    proc = subprocess.run(cmd, input=rgb.tobytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return proc.stdout


def synthesize_cut_synced_beat(
    out_mp3: str,
    duration: float,
    cuts_sec: List[float],
    style: str = "auto_trap",
) -> str:
    """Synthesize a clean royalty-free beat locked directly to the video's detected cut timestamps."""
    sr = 48000
    n = max(sr, int(round(duration * sr)))
    rng = np.random.default_rng(42 if style == "auto_trap" else 88)
    L = np.zeros(n, dtype=np.float64)
    R = np.zeros(n, dtype=np.float64)

    def add_st(start_s, sl, sr_sig=None):
        if sr_sig is None:
            sr_sig = sl
        i0 = int(round(start_s * sr))
        if i0 >= n:
            return
        if i0 < 0:
            sl, sr_sig, i0 = sl[-i0:], sr_sig[-i0:], 0
        ln = min(n - i0, len(sl))
        if ln > 0:
            L[i0 : i0 + ln] += sl[:ln]
            R[i0 : i0 + ln] += sr_sig[:ln]

    def bp(x, lo, hi):
        freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
        X = np.fft.rfft(x)
        m = np.ones_like(freqs)
        if lo > 0:
            m *= 1.0 / (1.0 + (lo / np.maximum(freqs, 1e-6)) ** 4)
        if hi < sr / 2:
            m *= 1.0 / (1.0 + (freqs / hi) ** 4)
        return np.fft.irfft(X * m, n=len(x))

    def kick(amp=0.88):
        t = np.arange(int(sr * 0.22)) / sr
        f = 46.0 + 120.0 * np.exp(-t * 44.0)
        ph = 2.0 * math.pi * np.cumsum(f) / sr
        k = np.sin(ph) * np.exp(-t * 14.0) + np.sin(2 * math.pi * 1900 * t) * np.exp(-t * 280) * 0.28
        return np.tanh(1.6 * k) * amp

    def bass808(f1, f2, dur_s, amp=0.62):
        t = np.arange(int(sr * dur_s)) / sr
        ratio = np.clip((t - dur_s * 0.55) / max(dur_s * 0.45, 0.06), 0.0, 1.0)
        smooth = 0.5 - 0.5 * np.cos(math.pi * ratio)
        f = f1 * ((f2 / f1) ** smooth) + 22.0 * np.exp(-t * 55.0)
        ph = 2.0 * math.pi * np.cumsum(f) / sr
        raw = np.sin(ph) + 0.16 * np.sin(2.0 * ph + 0.3)
        sat = np.tanh(2.1 * raw) / math.tanh(2.1)
        env = np.minimum(t / 0.006, 1.0) * np.exp(-t * 1.9) * np.clip((dur_s - t) / 0.03, 0.0, 1.0)
        return bp(sat * env, 28.0, 420.0) * amp

    def clap(amp=0.62):
        ln = int(sr * 0.26)
        t = np.arange(ln) / sr
        env = np.zeros(ln)
        for off, w in [(0.0, 0.75), (0.011, 0.85), (0.022, 1.0)]:
            dt = np.maximum(t - off, 0.0)
            env += (t >= off) * w * np.exp(-dt * 42.0)
        tail = np.exp(-t * 14.0) * 0.36
        cl = bp(rng.standard_normal(ln) * (env + tail), 950.0, 7200.0)
        cr = bp(rng.standard_normal(ln) * (env + tail), 950.0, 7200.0)
        body = np.sin(2 * math.pi * (195.0 + 70.0 * np.exp(-t * 90.0)) * t) * np.exp(-t * 36.0) * 0.4
        return np.tanh(1.3 * (cl * 0.72 + body)) * amp, np.tanh(1.3 * (cr * 0.72 + body)) * amp

    def hat(dur_s=0.05, open_h=False, pm=1.0, amp=0.20):
        if open_h:
            dur_s = 0.20
        ln = int(sr * dur_s)
        t = np.arange(ln) / sr
        sig = rng.standard_normal(ln) + 0.14 * (
            np.sin(2 * math.pi * 3240 * pm * t) + np.sin(2 * math.pi * 4980 * pm * t)
        )
        return bp(sig, 6800 * min(pm, 1.15), 16500) * np.minimum(t / 0.0015, 1.0) * np.exp(-t * (16 if open_h else 68)) * amp

    def chord(freqs, dur_s, amp=0.26):
        ln = int(sr * dur_s)
        t = np.arange(ln) / sr
        cl = np.zeros(ln)
        cr = np.zeros(ln)
        for idx, f in enumerate(freqs):
            sl = np.sin(2 * math.pi * f * 0.9982 * t) + 0.22 * np.sin(4 * math.pi * f * t) * np.exp(-t * 2.5)
            sr_ = np.sin(2 * math.pi * f * 1.0018 * t) + 0.22 * np.sin(4 * math.pi * f * t) * np.exp(-t * 2.5)
            cl += sl * (0.85 if idx % 2 == 0 else 0.65)
            cr += sr_ * (0.65 if idx % 2 == 0 else 0.85)
        env = np.minimum(t / 0.02, 1.0) * np.exp(-t * 0.85) * np.clip((dur_s - t) / 0.15, 0.0, 1.0)
        return bp(cl * env, 150.0, 3200.0) / len(freqs) * amp * 2.2, bp(cr * env, 150.0, 3200.0) / len(freqs) * amp * 2.2

    cuts_clean = sorted(set([0.0] + [c for c in cuts_sec if 0.2 < c < duration - 0.15]))
    end_cut = cuts_clean[-1] if len(cuts_clean) >= 3 and (duration - cuts_clean[-1]) < 2.2 else max(0.0, duration - 0.9)

    prog = [
        ([174.61, 207.65, 261.63, 311.13, 392.00], 43.65, 87.31),
        ([138.59, 174.61, 207.65, 261.63, 311.13], 69.30, 58.27),
        ([116.54, 138.59, 174.61, 207.65, 261.63], 58.27, 87.31),
        ([130.81, 164.81, 196.00, 233.08, 311.13], 65.41, 43.65),
    ]

    t_ch = 0.0
    ci = 0
    while t_ch < end_cut - 0.2:
        notes, _, _ = prog[ci % len(prog)]
        d_ch = min(1.95, end_cut - t_ch + 0.15)
        cl, cr = chord(notes, d_ch, amp=0.28 if style == "auto_trap" else 0.22)
        add_st(t_ch, cl, cr)
        t_ch += 1.85
        ci += 1

    for idx, ct in enumerate(cuts_clean):
        if ct >= end_cut:
            break
        nxt = cuts_clean[idx + 1] if idx + 1 < len(cuts_clean) else end_cut
        seg = max(0.35, min(1.05, nxt - ct))
        _, f1, f2 = prog[idx % len(prog)]
        if style == "auto_drill":
            add_st(ct, kick(0.92))
            if seg > 0.65:
                add_st(ct + seg * 0.62, kick(0.76))
            add_st(ct, bass808(f1, f2 * 1.5 if idx % 2 == 1 else f2, seg, amp=0.68))
        else:
            add_st(ct, kick(0.86))
            add_st(ct, bass808(f1, f2 if idx % 2 == 1 else f1, seg, amp=0.62))
        if idx % 2 == 1:
            cl, cr = clap(0.64)
            add_st(ct, cl, cr)
        if nxt < end_cut and (nxt - ct) > 0.55:
            for k in range(4):
                h = hat(0.04, False, 1.08 - 0.11 * k, 0.16 + 0.03 * k)
                add_st(nxt - 0.24 + k * 0.056, h * 0.85, h * 1.15)

    step = 0.105 if style == "auto_drill" else 0.120
    t_h, hi = 0.0, 0
    while t_h < end_cut - 0.08:
        vel = 0.22 if hi % 4 == 0 else (0.13 if hi % 2 == 1 else 0.18)
        is_open = (hi % 16 == 6)
        h = hat(open_h=is_open, amp=vel * (1.2 if is_open else 1.0))
        pan = 0.5 + 0.16 * math.sin(hi * 0.9)
        add_st(t_h + (0.011 if hi % 2 == 1 else 0.0), h * (1.0 - pan * 0.4), h * (0.6 + pan * 0.4))
        t_h += step
        hi += 1

    t_b = np.arange(int(sr * min(1.2, max(0.5, duration - end_cut)))) / sr
    fb = 43.65 + 48.0 * np.exp(-t_b * 16.0)
    phb = 2.0 * math.pi * np.cumsum(fb) / sr
    boom = (np.tanh(1.9 * np.sin(phb)) * np.exp(-t_b * 2.4) * 0.85
            + (np.sin(2 * math.pi * 349.23 * t_b) * 0.16 + np.sin(2 * math.pi * 523.25 * t_b) * 0.10) * np.exp(-t_b * 3.2))
    add_st(end_cut, boom * 0.90)

    fade_n = min(n, int(0.35 * sr))
    fade = np.linspace(1.0, 0.0, fade_n) ** 1.5
    L[-fade_n:] *= fade
    R[-fade_n:] *= fade
    L = np.tanh(L * 1.12) * 0.92
    R = np.tanh(R * 1.12) * 0.92

    wav_path = out_mp3 + ".wav"
    pcm = np.clip(np.stack([L, R], axis=1) * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", wav_path,
            "-af", "highpass=f=28,acompressor=threshold=-16dB:ratio=2.8:attack=8:release=110:makeup=2,loudnorm=I=-14:TP=-1.0:LRA=7",
            "-c:a", "libmp3lame", "-b:a", "192k", out_mp3,
        ],
        check=True,
    )
    try:
        os.remove(wav_path)
    except OSError:
        pass
    return out_mp3


def render_full_video(
    in_video: str,
    out_video: str,
    cuts: List[int],
    params: Dict,
    resolution: str = "1080p",
    audio_mode: str = "auto_trap",
    custom_audio_path: Optional[str] = None,
    progress_cb=None,
) -> Dict:
    meta = probe_video(in_video)
    src_w, src_h, fps, total = meta["width"], meta["height"], meta["fps"], meta["total_frames"]

    short_target = 1080 if resolution == "1080p" else 720
    if src_w <= src_h:
        out_w = short_target
        out_h = int(round(src_h * (short_target / src_w) / 2.0)) * 2
    else:
        out_h = short_target
        out_w = int(round(src_w * (short_target / src_h) / 2.0)) * 2

    silent_mp4 = out_video + ".silent.mp4"
    t0 = time.time()

    dec = subprocess.Popen(
        [
            FFMPEG, "-v", "error", "-i", in_video,
            "-vf", f"scale={out_w}:{out_h}:flags=lanczos",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        stdout=subprocess.PIPE,
    )
    enc = subprocess.Popen(
        [
            FFMPEG, "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{out_w}x{out_h}", "-r", f"{fps:.3f}", "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-maxrate", "18M", "-bufsize", "36M",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            silent_mp4,
        ],
        stdin=subprocess.PIPE,
    )

    frame_bytes = out_w * out_h * 3
    count = 0
    while True:
        raw = dec.stdout.read(frame_bytes)
        if len(raw) < frame_bytes:
            break
        frame = np.frombuffer(raw, dtype=np.uint8).reshape((out_h, out_w, 3))
        processed = process_frame(frame, count, cuts, params, fps=fps, total_frames=total)
        enc.stdin.write(processed.tobytes())
        count += 1
        if progress_cb and (count % 4 == 0 or count >= total):
            pct = min(92, int(round(92.0 * count / max(total, 1))))
            progress_cb(pct, count, total, "正在逐帧渲染特效...")

    dec.stdout.close()
    enc.stdin.close()
    dec.wait()
    enc.wait()

    if progress_cb:
        progress_cb(95, count, total, "正在合成音频与封装...")

    final_audio_src = None
    temp_audio = None
    if audio_mode in ("auto_trap", "auto_drill"):
        temp_audio = out_video + ".beat.mp3"
        cuts_sec = [c / max(fps, 1.0) for c in cuts]
        synthesize_cut_synced_beat(temp_audio, meta["duration"], cuts_sec, style=audio_mode)
        final_audio_src = temp_audio
    elif audio_mode == "custom_audio" and custom_audio_path and os.path.exists(custom_audio_path):
        final_audio_src = custom_audio_path
    elif audio_mode == "keep_original" and meta["has_audio"]:
        final_audio_src = in_video

    if final_audio_src:
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error",
                "-i", silent_mp4, "-i", final_audio_src,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                "-shortest", "-movflags", "+faststart",
                out_video,
            ],
            check=True,
        )
        os.remove(silent_mp4)
    else:
        os.replace(silent_mp4, out_video)

    if temp_audio and os.path.exists(temp_audio):
        try:
            os.remove(temp_audio)
        except OSError:
            pass

    elapsed = round(time.time() - t0, 1)
    if progress_cb:
        progress_cb(100, count, total, f"完成 ({elapsed}s)")

    return {
        "width": out_w,
        "height": out_h,
        "frames": count,
        "elapsed": elapsed,
        "size_bytes": os.path.getsize(out_video),
    }
