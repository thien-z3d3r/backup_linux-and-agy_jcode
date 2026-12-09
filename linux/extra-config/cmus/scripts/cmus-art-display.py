#!/usr/bin/env python3

import atexit
import colorsys
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

CACHE_DIR = Path.home() / ".cache" / "cmus-art"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")

FALLBACK_ASCII_VINYL = """
            .▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄.
        .▄█▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓█▄.
      ▄▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▄
    ▄▓▓▓▓▓▓▓▓▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▓▓▓▓▓▓▓▓▄
   █▓▓▓▓▓▓▀    .▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄.    ▀▓▓▓▓▓▓█
  █▓▓▓▓▓▀   .▄▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▄.   ▀▓▓▓▓▓█
 ▐▓▓▓▓▓   ▄▓▓▓▓▓▓▀▀▀▀▀▀▀▀▀▀▀▀▀▓▓▓▓▓▓▄   ▓▓▓▓▓▌
 █▓▓▓▓   ▓▓▓▓▓▀   .▄▄▄▄▄▄▄.   ▀▓▓▓▓▓   ▓▓▓▓█
 █▓▓▓▌  ▐▓▓▓▓   ▄█▓▓▓▓▓▓▓▓▓█▄   ▓▓▓▓▌  ▐▓▓▓█
 █▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓▓█▀ ▀█▓▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓█
 █▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓▓   ●   ▓▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓█
 █▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓▓█▄ ▄█▓▓▓▓▌  ▐▓▓▓▌  ▐▓▓▓█
 █▓▓▓▌  ▐▓▓▓▓   ▀█▓▓▓▓▓▓▓▓▓█▀   ▓▓▓▓▌  ▐▓▓▓█
 █▓▓▓▓   ▓▓▓▓▓▄   '▀▀▀▀▀▀▀'   ▄▓▓▓▓▓   ▓▓▓▓█
 ▐▓▓▓▓▓   ▀▓▓▓▓▓▓▄▄▄▄▄▄▄▄▄▄▄▄▓▓▓▓▓▓▀   ▓▓▓▓▓▌
  █▓▓▓▓▓▄   '▀▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▀'   ▄▓▓▓▓▓█
   █▓▓▓▓▓▓▄    '▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀'    ▄▓▓▓▓▓▓█
    ▀▓▓▓▓▓▓▓▓▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▓▓▓▓▓▓▓▓▀
      ▀▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▀
        '▀█▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓█▀'
            '▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀'
"""

FALLBACK_ASCII_STOPPED = """
  ██████╗███╗   ███╗██╗   ██╗███████╗
 ██╔════╝████╗ ████║██║   ██║██╔════╝
 ██║     ██╔████╔██║██║   ██║███████╗
 ██║     ██║╚██╔╝██║██║   ██║╚════██║
 ╚██████╗██║ ╚═╝ ██║╚██████╔╝███████║
  ╚═════╝╚═╝     ╚═╝ ╚═════╝ ╚══════╝

        C* Music Player (cmus)
      Select and play a track
"""


def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE_RE.sub("", text)


def visible_length(text: str) -> int:
    return len(strip_ansi(text))


def truncate_ansi(text: str, max_vis: int) -> tuple[str, int]:
    out = []
    vis = 0
    i = 0
    n = len(text)
    while i < n and vis < max_vis:
        m = ANSI_ESCAPE_RE.match(text, i)
        if m:
            out.append(m.group(0))
            i = m.end()
        else:
            out.append(text[i])
            vis += 1
            i += 1
    return "".join(out), vis


def overlay_bottom_right_tag(art_lines: list[str], tag: str) -> list[str]:
    if not art_lines:
        return art_lines
    tag_w = visible_length(tag)
    max_w = max(visible_length(line) for line in art_lines)
    if max_w < tag_w:
        return art_lines
    keep_w = max_w - tag_w
    prefix, vis = truncate_ansi(art_lines[-1], keep_w)
    pad = " " * max(0, keep_w - vis)
    new_last = f"{prefix}\033[0m{pad}{tag}"
    return art_lines[:-1] + [new_last]


def center_line(line: str, width: int) -> str:
    vis_len = visible_length(line)
    pad = max(0, (width - vis_len) // 2)
    return (" " * pad) + line


def extract_flac_picture(flac_path: str, out_path: str) -> bool:
    try:
        with open(flac_path, "rb") as f:
            header = f.read(4)
            if header != b"fLaC":
                return False
            while True:
                bh = f.read(4)
                if len(bh) < 4:
                    break
                is_last = (bh[0] & 0x80) != 0
                btype = bh[0] & 0x7F
                blen = int.from_bytes(bh[1:4], "big")
                data = f.read(blen)
                if btype == 6:  # picture block
                    mime_len = int.from_bytes(data[4:8], "big")
                    idx = 8 + mime_len
                    desc_len = int.from_bytes(data[idx : idx + 4], "big")
                    idx += 4 + desc_len + 16  # skip description, dimensions, depth
                    img_len = int.from_bytes(data[idx : idx + 4], "big")
                    idx += 4
                    img_data = data[idx : idx + img_len]
                    if img_data:
                        with open(out_path, "wb") as out_f:
                            out_f.write(img_data)
                        return True
                if is_last:
                    break
    except Exception:
        pass
    return False


def extract_cover_art(audio_file: str) -> str | None:
    if not audio_file or not os.path.exists(audio_file):
        return None

    try:
        mtime = os.path.getmtime(audio_file)
    except OSError:
        mtime = 0

    key = hashlib.md5(f"{audio_file}:{mtime}".encode("utf-8")).hexdigest()
    cached_img = CACHE_DIR / f"{key}.img"

    if cached_img.exists() and cached_img.stat().st_size > 0:
        return str(cached_img)

    if audio_file.lower().endswith(".flac"):
        if extract_flac_picture(audio_file, str(cached_img)):
            return str(cached_img)

    try:
        res = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                audio_file,
                "-an",
                "-update",
                "1",
                "-frames:v",
                "1",
                str(cached_img),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
        )
        if res.returncode == 0 and cached_img.exists() and cached_img.stat().st_size > 0:
            return str(cached_img)
    except Exception:
        pass

    song_dir = Path(audio_file).parent
    candidates = [
        "cover.jpg",
        "cover.png",
        "folder.jpg",
        "folder.png",
        "album.jpg",
        "album.png",
        "front.jpg",
        "front.png",
        "art.jpg",
        "art.png",
    ]
    for c in candidates:
        img_path = song_dir / c
        if img_path.exists() and img_path.stat().st_size > 0:
            return str(img_path)

    return None


def get_audio_properties(audio_file: str, duration: int = 0) -> dict:
    props = {
        "codec": "",
        "sample_rate": "",
        "bit_depth": "",
        "bit_rate": "",
        "sample_rate_hz": 0,
        "bit_depth_bits": 0,
    }
    if not audio_file or not os.path.exists(audio_file):
        return props

    try:
        res = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=codec_name,sample_rate,bits_per_raw_sample,bits_per_sample,bit_rate:format=bit_rate",
                "-of",
                "default=noprint_wrappers=1",
                audio_file,
            ],
            capture_output=True,
            text=True,
            timeout=2,
        )
        if res.returncode == 0:
            br_candidates = []
            bits_per_sample = 0
            for line in res.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip()
                    if k == "codec_name" and v:
                        props["codec"] = v.upper()
                    elif k == "sample_rate" and v and v != "N/A":
                        try:
                            sr = int(v)
                            props["sample_rate_hz"] = sr
                            if sr >= 1000:
                                props["sample_rate"] = f"{sr / 1000:.1f} kHz"
                            else:
                                props["sample_rate"] = f"{sr} Hz"
                        except ValueError:
                            props["sample_rate"] = v
                    elif k == "bits_per_raw_sample" and v and v != "N/A":
                        props["bit_depth"] = f"{v}-bit"
                        try:
                            props["bit_depth_bits"] = int(v)
                        except ValueError:
                            pass
                    elif k == "bits_per_sample" and v and v != "N/A":
                        try:
                            bits_per_sample = int(v)
                        except ValueError:
                            pass
                    elif k == "bit_rate" and v != "N/A":
                        br_candidates.append(v)

            if props["bit_depth_bits"] == 0 and bits_per_sample > 0:
                props["bit_depth_bits"] = bits_per_sample
                props["bit_depth"] = f"{bits_per_sample}-bit"

            if br_candidates:
                try:
                    chosen = br_candidates[0] if len(br_candidates) == 1 else br_candidates[-1]
                    kbps = int(chosen) // 1000
                    props["bit_rate"] = f"{kbps} kbps"
                except ValueError:
                    pass
    except Exception:
        pass

    if not props["bit_rate"] and duration > 0:
        try:
            fsize = os.path.getsize(audio_file)
            kbps = (fsize * 8) // (duration * 1000)
            props["bit_rate"] = f"{kbps} kbps"
        except Exception:
            pass

    return props


def get_cmus_status() -> dict:
    try:
        res = subprocess.run(
            ["cmus-remote", "-Q"],
            capture_output=True,
            text=True,
            timeout=1,
        )
        if res.returncode != 0:
            return {"status": "not_running"}
    except Exception:
        return {"status": "not_running"}

    data = {
        "status": "stopped",
        "file": "",
        "artist": "",
        "album": "",
        "title": "",
        "date": "",
        "duration": 0,
        "position": 0,
    }

    for line in res.stdout.splitlines():
        if line.startswith("status "):
            data["status"] = line.split(" ", 1)[1].strip()
        elif line.startswith("file "):
            data["file"] = line.split(" ", 1)[1].strip()
        elif line.startswith("duration "):
            try:
                data["duration"] = int(line.split(" ", 1)[1].strip())
            except ValueError:
                data["duration"] = 0
        elif line.startswith("position "):
            try:
                data["position"] = int(line.split(" ", 1)[1].strip())
            except ValueError:
                data["position"] = 0
        elif line.startswith("tag "):
            parts = line.split(" ", 2)
            if len(parts) >= 3:
                tag_name = parts[1].lower()
                tag_val = parts[2].strip()
                if tag_name in data and not data[tag_name]:
                    data[tag_name] = tag_val
                elif tag_name == "title":
                    data["title"] = tag_val
                elif tag_name == "artist":
                    data["artist"] = tag_val
                elif tag_name == "album":
                    data["album"] = tag_val
                elif tag_name == "date":
                    data["date"] = tag_val

    if not data["title"] and data["file"]:
        data["title"] = Path(data["file"]).stem

    return data


def format_time(seconds: int) -> str:
    m, s = divmod(max(0, seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


SYMBOL_PRESETS = {
    "detailed": "block+half+quad+sextant+braille+stipple+wedge+dot+diagonal",
    "hybrid": "block+half+quad+sextant+braille+stipple+wedge+dot+diagonal",
    "all": "all-wide-ascii-alpha-digit-alnum-bad",
    "braille": "braille",
    "sextant": "half+quad+sextant+block",
    "blocks": "block+border+half+quad+sextant",
}


def _parse_int(val: str, lo: int, hi: int, default: int) -> int:
    try:
        return max(lo, min(hi, int(val)))
    except ValueError:
        return default


def load_art_config() -> dict:
    cfg = {
        "symbols": SYMBOL_PRESETS["detailed"],
        "work": "9",
        "color_extractor": "median",
        "theme": "album",
        "frame": "auto",
        "cava": True,
        "cava_height": 3,
        "cava_fps": 30,
    }

    config_file = Path.home() / ".config" / "cmus" / "art.conf"
    if config_file.exists():
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = (s.strip() for s in line.split("=", 1))
                    k = k.lower()
                    if not v:
                        continue
                    if k == "symbols":
                        cfg["symbols"] = SYMBOL_PRESETS.get(v.lower(), v)
                    elif k == "work":
                        cfg["work"] = v
                    elif k in ("color_extractor", "extractor"):
                        cfg["color_extractor"] = v
                    elif k == "theme" and v.lower() in ("album", "catppuccin"):
                        cfg["theme"] = v.lower()
                    elif k == "frame" and v.lower() in ("auto", "rounded", "corners", "thin", "none"):
                        cfg["frame"] = v.lower()
                    elif k == "cava":
                        cfg["cava"] = v.lower() in ("1", "true", "yes", "on")
                    elif k == "cava_height":
                        cfg["cava_height"] = _parse_int(v, 1, 8, cfg["cava_height"])
                    elif k == "cava_fps":
                        cfg["cava_fps"] = _parse_int(v, 10, 60, cfg["cava_fps"])
        except Exception:
            pass

    if env_sym := os.environ.get("CMUS_ART_SYMBOLS", "").strip():
        cfg["symbols"] = SYMBOL_PRESETS.get(env_sym.lower(), env_sym)
    if env_work := os.environ.get("CMUS_ART_WORK", "").strip():
        cfg["work"] = env_work
    if env_extr := os.environ.get("CMUS_ART_COLOR_EXTRACTOR", "").strip():
        cfg["color_extractor"] = env_extr

    return cfg


CAVA_BLOCKS = " ▁▂▃▄▅▆▇█"
DEFAULT_PALETTE = {
    "primary": (137, 180, 250),
    "secondary": (203, 166, 247),
    "muted": (69, 71, 90),
    "frame": "rounded",
}


def _rgb_fg(rgb: tuple[int, int, int], bold: bool = False) -> str:
    prefix = "1;" if bold else ""
    return f"\033[{prefix}38;2;{rgb[0]};{rgb[1]};{rgb[2]}m"


def _tune_hsv(h: float, s: float, v: float, s_lo: float, s_hi: float, v_lo: float, v_hi: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(s_lo, min(s_hi, s)), max(v_lo, min(v_hi, v)))
    return int(r * 255), int(g * 255), int(b * 255)


def extract_palette(img_path: str | None) -> dict:
    if not img_path or not os.path.exists(img_path):
        return dict(DEFAULT_PALETTE)

    try:
        res = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error",
                "-i", img_path, "-vf", "scale=16:16",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
            ],
            capture_output=True,
            timeout=2,
        )
        raw = res.stdout
        if res.returncode != 0 or len(raw) < 768:
            return dict(DEFAULT_PALETTE)
    except Exception:
        return dict(DEFAULT_PALETTE)

    buckets: dict[int, list[float]] = {i: [0.0, 0.0, 0.0, 0.0] for i in range(12)}
    total_s = 0.0
    total_v = 0.0
    pixels = len(raw) // 3

    for i in range(0, pixels * 3, 3):
        h, s, v = colorsys.rgb_to_hsv(raw[i] / 255.0, raw[i + 1] / 255.0, raw[i + 2] / 255.0)
        total_s += s
        total_v += v
        if s < 0.12 or v < 0.12:
            continue
        w = (s ** 1.4) * (0.4 + 0.6 * v)
        b = buckets[int(h * 12) % 12]
        b[0] += w
        b[1] += h * w
        b[2] += s * w
        b[3] += v * w

    avg_s = total_s / max(1, pixels)
    avg_v = total_v / max(1, pixels)
    ranked = sorted(((b[0], idx, b) for idx, b in buckets.items() if b[0] > 0), reverse=True)

    if not ranked:
        return {
            "primary": (186, 194, 222),
            "secondary": (147, 153, 178),
            "muted": (88, 91, 112),
            "frame": "corners",
        }

    w1, idx1, b1 = ranked[0]
    h1, s1, v1 = b1[1] / w1, b1[2] / w1, b1[3] / w1
    primary = _tune_hsv(h1, s1, v1, 0.38, 0.85, 0.72, 0.96)

    sec = next(((w, b) for w, idx, b in ranked[1:] if min((idx - idx1) % 12, (idx1 - idx) % 12) >= 2), None)
    if sec:
        w2, b2 = sec
        secondary = _tune_hsv(b2[1] / w2, b2[2] / w2, b2[3] / w2, 0.35, 0.85, 0.74, 0.98)
    else:
        secondary = _tune_hsv(h1 + 0.1, s1, v1, 0.35, 0.82, 0.78, 0.98)

    muted = _tune_hsv(h1, s1 * 0.55, 0.42, 0.15, 0.45, 0.34, 0.48)
    if avg_s < 0.18:
        frame = "corners"
    elif avg_v < 0.32:
        frame = "thin"
    else:
        frame = "rounded"

    return {"primary": primary, "secondary": secondary, "muted": muted, "frame": frame}


def apply_art_frame(art_lines: list[str], style: str, border_rgb: tuple[int, int, int]) -> list[str]:
    if not art_lines or style == "none":
        return art_lines

    width = max(visible_length(line) for line in art_lines)
    color = _rgb_fg(border_rgb)
    padded = [f"{line}{' ' * (width - visible_length(line))}" for line in art_lines]

    if style == "corners":
        top = f"{color}┌─{' ' * max(0, width - 2)}─┐\033[0m"
        bot = f"{color}└─{' ' * max(0, width - 2)}─┘\033[0m"
        body = [f" {line} " for line in padded]
        return [top, *body, bot]

    tl, tr, bl, br, h, v = ("╭", "╮", "╰", "╯", "─", "│") if style == "rounded" else ("┌", "┐", "└", "┘", "─", "│")
    top = f"{color}{tl}{h * (width + 2)}{tr}\033[0m"
    bot = f"{color}{bl}{h * (width + 2)}{br}\033[0m"
    body = [f"{color}{v}\033[0m {line} {color}{v}\033[0m" for line in padded]
    return [top, *body, bot]


def _row_color(row: int, height: int, low: tuple[int, int, int], high: tuple[int, int, int]) -> str:
    t = row / (height - 1) if height > 1 else 0.0
    r, g, b = (int(lo + (hi - lo) * t) for lo, hi in zip(low, high))
    return f"\033[38;2;{r};{g};{b}m"


def render_cava_lines(bars: list[int], height: int, cols: int, palette: dict) -> list[str]:
    if height <= 0 or not bars:
        return []

    low, high = palette["primary"], palette["secondary"]
    idle = _rgb_fg(palette["muted"])
    lines = []
    for row in range(height - 1, -1, -1):
        base = row * 8
        color = _row_color(row, height, low, high)
        cells = [
            f"{color}{CAVA_BLOCKS[min(8, v - base)]}"
            if v > base
            else (f"{idle}▁" if row == 0 else " ")
            for v in bars
        ]
        lines.append(center_line(" ".join(cells) + "\033[0m", cols))
    return lines


class CavaReader:
    def __init__(self):
        self.available = shutil.which("cava") is not None
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._stop_ev = threading.Event()
        self._cfg_path = CACHE_DIR / f"cava-{os.getpid()}.conf"
        self._spec: tuple[int, int, int] | None = None
        self._bars: list[int] = []
        self._seq = 0
        atexit.register(self.stop)

    def ensure_running(self, num_bars: int, max_range: int, fps: int):
        num_bars -= num_bars % 2
        if not self.available or num_bars < 2 or max_range <= 0:
            self.stop()
            return

        spec = (num_bars, max_range, fps)
        if self._proc and self._proc.poll() is None and self._spec == spec:
            return

        self.stop()
        self._start(*spec)

    def _start(self, num_bars: int, max_range: int, fps: int):
        cfg = (
            f"[general]\nframerate = {fps}\nbars = {num_bars}\n"
            "autosens = 1\nsleep_timer = 1\n\n"
            "[output]\nmethod = raw\nraw_target = /dev/stdout\n"
            f"data_format = ascii\nchannels = mono\nascii_max_range = {max_range}\n"
            "bar_delimiter = 59\nframe_delimiter = 10\n\n"
            "[smoothing]\nmonstercat = 1\ngravity = 120\nnoise_reduction = 77\n"
        )
        try:
            self._cfg_path.write_text(cfg, encoding="utf-8")
            proc = subprocess.Popen(
                ["cava", "-p", str(self._cfg_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
        except OSError:
            return

        stop_ev = threading.Event()
        self._proc = proc
        self._stop_ev = stop_ev
        self._spec = (num_bars, max_range, fps)
        with self._lock:
            self._bars = [0] * num_bars
            self._seq += 1

        threading.Thread(
            target=self._read_loop,
            args=(proc, stop_ev, num_bars, max_range),
            daemon=True,
        ).start()

    def _read_loop(self, proc: subprocess.Popen, stop_ev: threading.Event, num_bars: int, max_range: int):
        try:
            for line in proc.stdout:
                if stop_ev.is_set():
                    break
                parts = line.strip().rstrip(";").split(";")
                if len(parts) < num_bars:
                    continue
                vals = [max(0, min(max_range, int(p))) if p.isdigit() else 0 for p in parts[:num_bars]]
                with self._lock:
                    if vals != self._bars:
                        self._bars = vals
                        self._seq += 1
        except (OSError, ValueError):
            pass

    def get_bars(self, num_bars: int) -> tuple[list[int], int]:
        with self._lock:
            bars = list(self._bars) if len(self._bars) == num_bars else [0] * num_bars
            return bars, self._seq

    def stop(self):
        self._stop_ev.set()
        proc, self._proc, self._spec = self._proc, None, None
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                proc.kill()
        self._cfg_path.unlink(missing_ok=True)


def render_art(img_path: str | None, width: int, height: int) -> list[str]:
    if not img_path:
        lines = []
        for line in FALLBACK_ASCII_VINYL.strip("\n").split("\n"):
            lines.append(f"\033[38;2;203;166;247m{line}\033[0m")
        return lines

    target_w = max(10, width)
    target_h = max(5, height)

    cfg = load_art_config()

    cmd = [
        "chafa",
        "-f",
        "symbols",
        f"--symbols={cfg['symbols']}",
        "--color-space=din99d",
        f"--color-extractor={cfg['color_extractor']}",
        "-c",
        "full",
        "-w",
        str(cfg["work"]),
        "--scale=max",
        f"--size={target_w}x{target_h}",
        img_path,
    ]

    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if res.returncode == 0 and res.stdout.strip():
            clean = (
                res.stdout.replace("\x1b[?25h", "")
                .replace("\x1b[?25l", "")
                .strip("\n")
            )
            return clean.split("\n")
    except Exception:
        pass

    return [line for line in FALLBACK_ASCII_VINYL.strip("\n").split("\n")]


class DisplayManager:
    def __init__(self):
        self.running = True
        self.last_file = ""
        self.last_img_path = None
        self.last_art_lines = []
        self.last_audio_props = {}
        self.last_palette = dict(DEFAULT_PALETTE)
        self.last_size = (0, 0)
        self.last_printed_lines = 0
        self.last_frame_key = None
        self.last_status_info = {"status": "not_running"}
        self.last_status_poll = 0.0
        self.force_status_poll = True
        self.art_config = load_art_config()
        self.cava = CavaReader()
        self.cava_row = 0
        self.cava_height = 0
        self.cava_bars_count = 0
        self.last_cava_seq = -1

        signal.signal(signal.SIGINT, self.cleanup)
        signal.signal(signal.SIGTERM, self.cleanup)
        signal.signal(signal.SIGWINCH, self.on_resize)
        signal.signal(signal.SIGUSR1, self.on_signal)

    def cleanup(self, *args):
        self.running = False
        self.cava.stop()
        sys.stdout.write("\033[?25h\033[0m\n")
        sys.stdout.flush()
        sys.exit(0)

    def on_resize(self, *args):
        self.last_size = (0, 0)

    def on_signal(self, *args):
        self.art_config = load_art_config()
        self.last_frame_key = None
        self.last_art_lines = []
        self.force_status_poll = True

    def _stop_cava(self):
        self.cava.stop()
        self.cava_row = 0
        self.cava_height = 0

    def _cava_height(self, rows: int) -> int:
        if not (self.art_config["cava"] and self.cava.available and rows >= 14):
            return 0
        return min(self.art_config["cava_height"], rows - 13)

    def _redraw_cava(self, cols: int, rows: int):
        if self.cava_row <= 0 or self.cava_height <= 0 or self.cava_bars_count <= 0:
            return
        bars, seq = self.cava.get_bars(self.cava_bars_count)
        if seq == self.last_cava_seq:
            return
        self.last_cava_seq = seq
        lines = render_cava_lines(bars, self.cava_height, cols, self.last_palette)
        buf = [
            f"\033[{self.cava_row + idx};1H{line}\033[K"
            for idx, line in enumerate(lines)
            if self.cava_row + idx < rows
        ]
        if buf:
            sys.stdout.write("".join(buf))
            sys.stdout.flush()

    def run(self):
        sys.stdout.write("\033[?25l\033[2J\033[H")
        sys.stdout.flush()

        while self.running:
            try:
                self.draw_frame()
            except Exception:
                pass
            playing = self.last_status_info.get("status") == "playing"
            time.sleep(1.0 / self.art_config["cava_fps"] if playing and self.cava_height else 0.25)

    def draw_frame(self):
        cols, rows = shutil.get_terminal_size((80, 24))

        if (cols, rows) != self.last_size:
            self.last_size = (cols, rows)
            self.last_art_lines = []
            self.last_frame_key = None
            self.cava_row = 0
            sys.stdout.write("\033[2J\033[H")
            sys.stdout.flush()

        now = time.monotonic()
        if self.force_status_poll or (now - self.last_status_poll) >= 0.4:
            self.last_status_info = get_cmus_status()
            self.last_status_poll = now
            self.force_status_poll = False

        status_info = self.last_status_info
        cava_h = self._cava_height(rows)

        frame_key = (
            status_info.get("status"),
            status_info.get("file"),
            status_info.get("position"),
            cols,
            rows,
            cava_h,
        )

        if frame_key == self.last_frame_key:
            if status_info.get("status") == "playing":
                self._redraw_cava(cols, rows)
            return

        self.last_frame_key = frame_key
        out_lines = []

        if status_info["status"] == "not_running":
            self._stop_cava()
            banner_lines = FALLBACK_ASCII_STOPPED.strip("\n").split("\n")
            top_pad = max(0, (rows - len(banner_lines) - 4) // 2)
            for _ in range(top_pad):
                out_lines.append("")
            for l in banner_lines:
                out_lines.append(center_line(f"\033[1;38;2;137;220;235m{l}\033[0m", cols))
            out_lines.append("")
            out_lines.append(center_line("\033[38;2;249;226;175mWaiting for cmus to start...\033[0m", cols))
        elif status_info["status"] == "stopped" or not status_info["file"]:
            self._stop_cava()
            banner_lines = FALLBACK_ASCII_STOPPED.strip("\n").split("\n")
            top_pad = max(0, (rows - len(banner_lines) - 4) // 2)
            for _ in range(top_pad):
                out_lines.append("")
            for l in banner_lines:
                out_lines.append(center_line(f"\033[1;38;2;137;220;235m{l}\033[0m", cols))
            out_lines.append("")
            out_lines.append(center_line("\033[38;2;108;112;134m[ ⏹ STOPPED ]\033[0m", cols))
        else:
            curr_file = status_info["file"]
            cava_extra = (cava_h + 1) if cava_h > 0 else 0
            frame_cfg = self.art_config["frame"]
            frame_pad = 0 if frame_cfg == "none" else 2
            reserved_meta_lines = 7 + cava_extra + frame_pad
            avail_art_h = max(5, rows - reserved_meta_lines)
            avail_art_w = max(10, cols - 4 - (frame_pad * 2))

            if curr_file != self.last_file or not self.last_art_lines:
                self.last_file = curr_file
                self.last_img_path = extract_cover_art(curr_file)
                self.last_palette = (
                    extract_palette(self.last_img_path)
                    if self.art_config["theme"] == "album"
                    else dict(DEFAULT_PALETTE)
                )
                art_lines = render_art(
                    self.last_img_path, avail_art_w, avail_art_h
                )
                self.last_audio_props = get_audio_properties(
                    curr_file, status_info["duration"]
                )
                is_hires = (
                    self.last_audio_props.get("bit_depth_bits", 0) >= 24
                    or self.last_audio_props.get("sample_rate_hz", 0) >= 48000
                )
                if is_hires:
                    hires_tag = "\033[1;38;2;30;30;46;48;2;249;226;175m Hi-RES \033[0m"
                    art_lines = overlay_bottom_right_tag(art_lines, hires_tag)
                frame_style = self.last_palette["frame"] if frame_cfg == "auto" else frame_cfg
                art_lines = apply_art_frame(art_lines, frame_style, self.last_palette["muted"])
                self.last_art_lines = art_lines

            palette = self.last_palette
            art_h = len(self.last_art_lines)
            total_content_lines = art_h + 6 + cava_extra
            top_pad = max(0, (rows - total_content_lines) // 2)

            for _ in range(top_pad):
                out_lines.append("")

            for art_line in self.last_art_lines:
                out_lines.append(center_line(art_line, cols))

            out_lines.append("")

            title = status_info["title"] or "Unknown Title"
            artist = status_info["artist"] or "Unknown Artist"
            album = status_info["album"] or ""
            date = status_info["date"] or ""

            max_text_w = max(10, cols - 6)
            if len(title) > max_text_w:
                title = title[: max_text_w - 3] + "..."
            if len(artist) > max_text_w:
                artist = artist[: max_text_w - 3] + "..."

            out_lines.append(center_line(f"\033[1;38;2;205;214;244m{title}\033[0m", cols))

            album_str = f" - {album}" if album else ""
            if date:
                album_str += f" ({date.split('/')[0]})"
            artist_line = f"{artist}{album_str}"
            if len(artist_line) > max_text_w:
                artist_line = artist_line[: max_text_w - 3] + "..."
            out_lines.append(center_line(f"{_rgb_fg(palette['secondary'])}{artist_line}\033[0m", cols))

            spec_parts = []
            codec = self.last_audio_props.get("codec")
            if codec:
                spec_parts.append(f"\033[1;38;2;137;220;235m{codec}\033[0m")
            depth = self.last_audio_props.get("bit_depth")
            if depth:
                spec_parts.append(f"\033[38;2;249;226;175m{depth}\033[0m")
            sr = self.last_audio_props.get("sample_rate")
            if sr:
                spec_parts.append(f"\033[38;2;166;227;161m{sr}\033[0m")
            br = self.last_audio_props.get("bit_rate")
            if br:
                spec_parts.append(f"\033[38;2;203;166;247m{br}\033[0m")

            if spec_parts:
                dot = f"{_rgb_fg(palette['muted'])} • \033[0m"
                specs_line = dot.join(spec_parts)
                out_lines.append(center_line(specs_line, cols))
            else:
                out_lines.append("")

            pos = status_info["position"]
            dur = status_info["duration"]
            pos_str = format_time(pos)
            dur_str = format_time(dur) if dur > 0 else "--:--"

            state_badge = (
                f"{_rgb_fg(palette['primary'], bold=True)}▶\033[0m"
                if status_info["status"] == "playing"
                else "\033[1;38;2;249;226;175m⏸\033[0m"
            )

            time_labels_w = len(pos_str) + len(dur_str) + 6
            bar_w = max(6, min(cols - time_labels_w, 32))
            if dur > 0:
                filled_w = int((pos / dur) * bar_w)
                filled_w = max(0, min(bar_w, filled_w))
            else:
                filled_w = 0

            empty_w = bar_w - filled_w
            bar_str = f"{_rgb_fg(palette['primary'], bold=True)}{'━' * filled_w}\033[0m{_rgb_fg(palette['muted'])}{'─' * max(0, empty_w)}\033[0m"
            time_styled = f"\033[38;2;186;194;222m{pos_str}\033[0m"
            dur_styled = f"\033[38;2;166;173;200m{dur_str}\033[0m"
            prog_line = f"{state_badge}  {time_styled} [{bar_str}] {dur_styled}"
            out_lines.append(center_line(prog_line, cols))

            if cava_h > 0:
                target_bars = max(8, min(32, (visible_length(prog_line) + 1) // 2))
                target_bars -= target_bars % 2
                self.cava_height = cava_h
                self.cava_bars_count = target_bars
                if status_info["status"] == "playing":
                    self.cava.ensure_running(target_bars, cava_h * 8, self.art_config["cava_fps"])
                    bars, self.last_cava_seq = self.cava.get_bars(target_bars)
                else:
                    bars, self.last_cava_seq = [0] * target_bars, -1

                out_lines.append("")
                self.cava_row = len(out_lines) + 1
                out_lines.extend(render_cava_lines(bars, cava_h, cols, palette))
            else:
                self._stop_cava()

        out_lines = out_lines[: rows - 1]

        buf = ["\033[H"]
        for line in out_lines:
            buf.append(line + "\033[K\n")

        if self.last_printed_lines > len(out_lines):
            for _ in range(self.last_printed_lines - len(out_lines)):
                buf.append("\033[K\n")
        self.last_printed_lines = len(out_lines)

        sys.stdout.write("".join(buf))
        sys.stdout.flush()


def main():
    display = DisplayManager()
    display.run()


if __name__ == "__main__":
    main()
