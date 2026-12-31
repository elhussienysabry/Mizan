"""Render the 90-second MIZAN product film from real demo captures."""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
VIDEO_DIR = Path(__file__).resolve().parent
CAPTURE = ROOT / "demo" / "capture"
FONT_DIR = VIDEO_DIR / "fonts"
WORK = VIDEO_DIR / "work"
OUT = VIDEO_DIR / "mizan-demo.mp4"

W, H, FPS, DURATION = 1920, 1080, 30, 90
BOARD = (25, 40, 31)
BOARD_DEEP = (19, 31, 24)
SURFACE = (29, 46, 36)
ELEVATED = (36, 56, 44)
PAPER = (205, 177, 138)
INK = (244, 240, 228)
INK_SOFT = (196, 190, 172)
ACCENT = (240, 212, 119)
SUCCESS = (168, 217, 180)
DANGER = (243, 183, 146)
INFO = (157, 195, 221)
PINK = (234, 169, 180)
PAPER_INK = (43, 38, 32)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


F_DISPLAY = lambda size: font("ClashDisplay-Bold.ttf", size)
F_DISPLAY_MED = lambda size: font("ClashDisplay-Semibold.ttf", size)
F_SANS = lambda size: font("AtkinsonHyperlegible-Regular.ttf", size)
F_SANS_B = lambda size: font("AtkinsonHyperlegible-Bold.ttf", size)
F_MONO = lambda size: font("JetBrainsMono.ttf", size)
F_BRAND = lambda size: font("PatrickHand.ttf", size)
F_SCRIPT = lambda size: font("Caveat.ttf", size)


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out(t: float) -> float:
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def scene_t(t: float, start: float, end: float) -> float:
    return clamp((t - start) / (end - start))


def mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2, strict=True))


def board_background() -> Image.Image:
    img = Image.new("RGB", (W, H), BOARD)
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 28):
        draw.line((x, 0, x, H), fill=(244, 240, 228, 12))
    for y in range(0, H, 28):
        draw.line((0, y, W, y), fill=(244, 240, 228, 12))
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse((-200, -180, 720, 520), fill=(240, 212, 119, 22))
    od.ellipse((1280, -160, 2100, 420), fill=(157, 195, 221, 18))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


BG = board_background()


def draw_logo(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0) -> None:
    r = int(46 * scale)
    draw.rounded_rectangle(
        (cx - r, cy - r, cx + r, cy + r),
        radius=int(10 * scale),
        fill=BOARD_DEEP,
        outline=INK,
        width=max(2, int(2 * scale)),
    )
    draw.ellipse((cx - int(30 * scale), cy - int(30 * scale), cx + int(30 * scale), cy + int(30 * scale)), outline=INK, width=max(2, int(3 * scale)))
    draw.text((cx, cy + 2), "M", font=F_DISPLAY(int(36 * scale)), fill=ACCENT, anchor="mm")


def rounded_card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    radius: int = 14,
) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def paste_ken_burns(base: Image.Image, shot: Image.Image, t: float, zoom: float = 0.08) -> None:
    scale = 1.0 + zoom * t
    nw, nh = int(W * scale), int(H * scale)
    framed = shot.resize((nw, nh), Image.Resampling.LANCZOS)
    x = int((nw - W) * (0.15 + 0.7 * t))
    y = int((nh - H) * (0.2 + 0.4 * t))
    base.paste(framed.crop((x, y, x + W, y + H)), (0, 0))


def load_shot(name: str) -> Image.Image:
    shot = Image.open(CAPTURE / "ui" / name).convert("RGB")
    if shot.size == (W, H):
        return shot
    scale = min(W / shot.width, H / shot.height)
    nw, nh = int(shot.width * scale), int(shot.height * scale)
    framed = shot.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (W, H), BOARD)
    canvas.paste(framed, ((W - nw) // 2, (H - nh) // 2))
    return canvas


def load_cli(name: str) -> str:
    return (CAPTURE / "cli" / name).read_text(encoding="utf-8")


def draw_terminal(img: Image.Image, text: str, title: str, progress: float) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    rounded_card(draw, (80, 90, 1840, 860), (16, 24, 20), ACCENT, 18)
    draw.rectangle((80, 90, 1840, 150), fill=(29, 46, 36, 255))
    draw.ellipse((108, 110, 128, 130), fill=DANGER)
    draw.ellipse((140, 110, 160, 130), fill=ACCENT)
    draw.ellipse((172, 110, 192, 130), fill=SUCCESS)
    draw.text((220, 120), title, font=F_SANS_B(22), fill=INK, anchor="lm")
    wrapped: list[str] = []
    for raw in text.splitlines():
        if len(raw) <= 124:
            wrapped.append(raw)
            continue
        start = 0
        while start < len(raw):
            wrapped.append(raw[start : start + 124])
            start += 124
    visible = max(1, int(len(wrapped) * ease_out(min(1.0, progress * 2.4))))
    shown = wrapped[:visible]
    if len(shown) > 28:
        shown = shown[-28:]
    y = 176
    mono = font("NotoSansMono-Regular.ttf", 17)
    for line in shown:
        color = ACCENT if line.startswith("$") else INK
        if "Confirmed" in line or "50.00" in line or "COMPLETED" in line:
            color = SUCCESS
        if "Unmatched" in line or "invalid" in line.lower() or "12O.50" in line:
            color = DANGER
        draw.text((112, y), line, font=mono, fill=color)
        y += 23
        if y > 830:
            break


def draw_metric_chip(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, value: str, color: tuple[int, int, int]) -> None:
    rounded_card(draw, (x, y, x + 280, y + 120), PAPER, radius=12)
    draw.text((x + 20, y + 22), label.upper(), font=F_SANS_B(16), fill=PAPER_INK)
    draw.text((x + 20, y + 58), value, font=F_DISPLAY(36), fill=PAPER_INK)
    draw.rectangle((x, y, x + 8, y + 120), fill=color)


RESULTS = json.loads((CAPTURE / "results.json").read_text(encoding="utf-8"))
SHOTS = {
    "overview": load_shot("01-overview.png"),
    "results": load_shot("02-results.png"),
    "analytics": load_shot("08-analytics-run.png"),
    "exceptions": load_shot("04-exceptions.png"),
    "ingestion": load_shot("09-ingestion-run.png"),
    "financials": load_shot("11-results-financials.png"),
    "evidence": load_shot("12-evidence-packet.png")
    if (CAPTURE / "ui" / "12-evidence-packet.png").exists()
    else load_shot("11-results-financials.png"),
}
CLI = {
    "ingest": load_cli("02-ingest.txt"),
    "canon": load_cli("04-canonicalize.txt"),
    "execute": load_cli("08-matching-execute.txt"),
    "show_open": load_cli("09-matching-show-open.txt"),
    "finalize": load_cli("10-matching-finalize.txt"),
    "show": load_cli("11-matching-show.txt"),
    "evidence": load_cli("12-evidence-list.txt"),
    "packet": load_cli("13-evidence-show.txt"),
    "analyze": load_cli("14-analyze.txt"),
}

CARDS = [
    ("ORDER", "NS-REF-1001", "100.00 EGP", SUCCESS),
    ("PAYMENT", "GW-1001", "100.00 EGP", INFO),
    ("ORDER", "NS-REF-1002", "200.00 EGP", DANGER),
    ("PAYMENT", "GW-1003A", "300.00 EGP", ACCENT),
    ("PAYMENT", "GW-1003B", "300.00 EGP", ACCENT),
    ("ORDER", "NS-REF-1004", "400.00 EGP", PINK),
    ("PAYMENT", "GW-1004", "350.00 EGP", PINK),
    ("LINE", "GW-EXTRA", "80.00 EGP", DANGER),
    ("ORDER", "NS-REF-BAD", "12O.50", DANGER),
]


def render_hook(t: float) -> Image.Image:
    img = BG.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    local = scene_t(t, 0, 8)
    for i, (kind, ref, amount, color) in enumerate(CARDS):
        appear = ease_out(clamp((local - i * 0.06) / 0.25))
        x = 80 + (i % 3) * 600
        y = 160 + (i // 3) * 220
        y += int((1 - appear) * 80)
        if appear <= 0:
            continue
        rounded_card(draw, (x, y, x + 540, y + 180), SURFACE, color, 16)
        draw.text((x + 28, y + 28), kind, font=F_SANS_B(18), fill=color)
        draw.text((x + 28, y + 68), ref, font=F_DISPLAY(34), fill=INK)
        draw.text((x + 28, y + 118), amount, font=F_MONO(28), fill=ACCENT)
    if local > 0.35:
        draw.text((W // 2, 70), "Money moves.", font=F_DISPLAY(72), fill=INK, anchor="mm")
    if local > 0.62:
        draw.text((W // 2, 1020), "But does it reconcile?", font=F_DISPLAY(56), fill=ACCENT, anchor="mm")
    return img


ARCH = [
    ("Source systems", 180, 250, INFO),
    ("Ingestion", 480, 250, SUCCESS),
    ("Canonicalization", 820, 250, ACCENT),
    ("Matching engine", 1180, 250, PINK),
    ("Evidence", 1540, 250, INFO),
    ("Financial analysis", 480, 620, DANGER),
    ("Exceptions", 860, 620, ACCENT),
    ("PostgreSQL", 1240, 620, SUCCESS),
    ("Application API", 480, 880, INFO),
    ("Web UI", 980, 880, ACCENT),
]


def render_architecture(t: float, follow: bool = False) -> Image.Image:
    img = BG.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    local = scene_t(t, 52, 64) if follow else scene_t(t, 8, 20)
    zoom = 1.0 + 0.08 * math.sin(local * math.pi)
    draw.text((W // 2, 70), "One reconciliation path." if not follow else "Follow the data.", font=F_DISPLAY(48), fill=INK, anchor="mm")
    centers = {}
    cards = []
    for i, (label, x, y, color) in enumerate(ARCH):
        appear = 1.0 if follow else ease_out(clamp((local - i * 0.012) / 0.10))
        if appear <= 0:
            continue
        sx = int(W / 2 + (x - W / 2) * zoom)
        sy = int(H / 2 + (y - H / 2) * zoom)
        centers[label] = (sx, sy, appear, color)
        cards.append((label, sx, sy, color, appear))
    edges = [
        ("Source systems", "Ingestion"),
        ("Ingestion", "Canonicalization"),
        ("Canonicalization", "Matching engine"),
        ("Matching engine", "Evidence"),
        ("Matching engine", "Financial analysis"),
        ("Financial analysis", "Exceptions"),
        ("Evidence", "PostgreSQL"),
        ("Exceptions", "PostgreSQL"),
        ("PostgreSQL", "Application API"),
        ("Application API", "Web UI"),
    ]
    for start, end in edges:
        if start in centers and end in centers and centers[start][2] > 0.6 and centers[end][2] > 0.6:
            color = SUCCESS if end == "Evidence" else (DANGER if end == "Financial analysis" else ACCENT)
            draw.line((centers[start][0], centers[start][1], centers[end][0], centers[end][1]), fill=(*color, 200), width=3)
    for label, sx, sy, color, appear in cards:
        rounded_card(draw, (sx - 130, sy - 42, sx + 130, sy + 42), SURFACE, color, 12)
        draw.text((sx, sy), label, font=F_SANS_B(20), fill=INK, anchor="mm")
    if follow:
        path = [
            (180, 250),
            (480, 250),
            (820, 250),
            (1180, 250),
            (1540, 250),
            (480, 620),
            (980, 880),
        ]
        idx = min(len(path) - 2, int(local * (len(path) - 1)))
        frac = (local * (len(path) - 1)) - idx
        x = lerp(path[idx][0], path[idx + 1][0], frac)
        y = lerp(path[idx][1], path[idx + 1][1], frac)
        draw.ellipse((x - 16, y - 16, x + 16, y + 16), fill=ACCENT)
        draw.text((160, 980), "Matched records stay confirmed. Discrepancies stay visible.", font=F_SANS(24), fill=INK_SOFT)
    return img


def render_cli_scene(t: float) -> Image.Image:
    img = BG.copy()
    if t < 25:
        draw_terminal(img, CLI["ingest"], "mizan ingest", scene_t(t, 20, 25))
        title = "Ingestion preserves every source row."
        chips = [("Valid records", "18", SUCCESS), ("Invalid records", "1", DANGER), ("Technical issues", "1", ACCENT)]
    elif t < 30:
        draw_terminal(img, CLI["canon"], "mizan canonicalize", scene_t(t, 25, 30))
        title = "Canonicalization writes 18 approved records."
        chips = [("Eligible", "18", INFO), ("Successful", "18", SUCCESS), ("Failed", "0", ACCENT)]
    elif t < 38:
        if t < 33:
            text = CLI["execute"]
            progress = scene_t(t, 30, 33)
        elif t < 35.5:
            text = CLI["show_open"]
            progress = scene_t(t, 33, 35.5)
        elif t < 36.6:
            text = CLI["finalize"]
            progress = scene_t(t, 35.5, 36.6)
        else:
            text = CLI["show"]
            progress = scene_t(t, 36.6, 38)
        draw_terminal(img, text, "mizan matching", progress)
        title = "Matching stays Open until evidence and finalize."
        chips = [("Confirmed matches", "6", SUCCESS), ("Ambiguous", "1", ACCENT), ("Unmatched", "3", DANGER)]
    elif t < 44:
        text = CLI["evidence"] if t < 41 else CLI["packet"]
        draw_terminal(img, text, "mizan evidence", scene_t(t, 38, 44))
        title = "Every engine-evaluated outcome keeps an evidence packet."
        chips = [("Evidence packets", "10", INFO), ("Provenance", "engine_evaluated", SUCCESS), ("Caller-declared", "0", ACCENT)]
    else:
        draw_terminal(img, CLI["analyze"], "mizan analyze", scene_t(t, 44, 52))
        title = "Financial analysis records the 50.00 EGP difference."
        chips = [("Order amount", "400.00 EGP", PINK), ("Payment amount", "350.00 EGP", INFO), ("Difference", "50.00 EGP", DANGER)]
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle((0, 0, W, 78), fill=(19, 31, 24, 230))
    draw.text((40, 40), title, font=F_SANS_B(28), fill=INK, anchor="lm")
    if t >= 22:
        for i, (label, value, color) in enumerate(chips):
            draw_metric_chip(draw, 80 + i * 300, 890, label, value, color)
    return img


def render_product(t: float) -> Image.Image:
    local = scene_t(t, 64, 78)
    if local < 0.22:
        shot, label = SHOTS["overview"], "Overview"
        p = local / 0.22
    elif local < 0.44:
        shot, label = SHOTS["results"], "Matching results"
        p = (local - 0.22) / 0.22
    elif local < 0.62:
        shot, label = SHOTS["evidence"], "Evidence packets"
        p = (local - 0.44) / 0.18
    elif local < 0.80:
        shot, label = SHOTS["exceptions"], "Exceptions"
        p = (local - 0.62) / 0.18
    else:
        shot, label = SHOTS["analytics"], "Analytics"
        p = (local - 0.80) / 0.20
    img = Image.new("RGB", (W, H), BOARD)
    paste_ken_burns(img, shot, ease_in_out(p), zoom=0.07)
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle((48, 48, 520, 120), radius=12, fill=(19, 31, 24, 220))
    draw.text((72, 84), label, font=F_DISPLAY(32), fill=ACCENT, anchor="lm")
    return img


def render_montage(t: float) -> Image.Image:
    local = scene_t(t, 78, 85)
    frames = [
        SHOTS["ingestion"],
        SHOTS["results"],
        SHOTS["exceptions"],
        SHOTS["analytics"],
        SHOTS["overview"],
    ]
    idx = min(len(frames) - 1, int(local * len(frames)))
    img = frames[idx].copy()
    overlay = Image.new("RGBA", (W, H), (19, 31, 24, 70))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    labels = ["CLI", "Application layer", "Matching engine", "Evidence", "Web UI"]
    draw.rounded_rectangle((80, 940, 1840, 1020), radius=12, fill=(19, 31, 24, 230))
    draw.text((W // 2, 980), "  →  ".join(labels), font=F_SANS_B(28), fill=ACCENT, anchor="mm")
    return img


def render_finale(t: float) -> Image.Image:
    img = BG.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    local = scene_t(t, 85, 90)
    scale = 0.8 + 0.4 * ease_out(local)
    draw_logo(draw, W // 2, 360, scale=1.8 * scale)
    if local > 0.25:
        draw.text((W // 2, 560), "MIZAN", font=F_DISPLAY(96), fill=INK, anchor="mm")
        draw.text((W // 2, 640), "Financial Reconciliation Engine", font=F_BRAND(42), fill=ACCENT, anchor="mm")
    if local > 0.5:
        draw.text(
            (W // 2, 760),
            "From fragmented transactions to trusted financial evidence.",
            font=F_SANS(32),
            fill=INFO,
            anchor="mm",
        )
    return img


def render_frame(index: int) -> Image.Image:
    t = index / FPS
    if t < 8:
        frame = render_hook(t)
    elif t < 20:
        frame = render_architecture(t)
    elif t < 52:
        frame = render_cli_scene(t)
    elif t < 64:
        frame = render_architecture(t, follow=True)
    elif t < 78:
        frame = render_product(t)
    elif t < 85:
        frame = render_montage(t)
    else:
        frame = render_finale(t)
    # short crossfade at scene boundaries
    boundaries = (8, 20, 52, 64, 78, 85)
    for boundary in boundaries:
        delta = t - boundary
        if 0 <= delta < 0.25:
            prev = render_frame_raw(boundary - 0.001)
            frame = Image.blend(prev, frame, delta / 0.25)
            break
    return frame


def render_frame_raw(t: float) -> Image.Image:
    if t < 8:
        return render_hook(t)
    if t < 20:
        return render_architecture(t)
    if t < 52:
        return render_cli_scene(t)
    if t < 64:
        return render_architecture(t, follow=True)
    if t < 78:
        return render_product(t)
    if t < 85:
        return render_montage(t)
    return render_finale(t)


def synth_audio(path: Path) -> None:
    sr = 48000
    n = sr * DURATION
    t = np.arange(n) / sr
    audio = np.zeros(n, dtype=np.float64)
    bpm = 118
    beat = 60.0 / bpm

    def env_tone(freq: float, start: float, dur: float, amp: float, decay: float = 8.0) -> None:
        i0 = int(start * sr)
        length = int(dur * sr)
        if i0 >= n:
            return
        tt = np.arange(length) / sr
        wave_ = np.sin(2 * np.pi * freq * tt) * np.exp(-decay * tt) * amp
        i1 = min(n, i0 + length)
        audio[i0:i1] += wave_[: i1 - i0]

    # groove
    for i, start in enumerate(np.arange(0, DURATION, beat)):
        env_tone(62, start, 0.18, 0.55, 14)  # kick
        if i % 2 == 1:
            env_tone(180, start, 0.08, 0.18, 22)  # snare body
        env_tone(920, start + beat / 2, 0.04, 0.06, 40)  # hat
        env_tone(110 if i % 4 < 2 else 146.8, start, 0.22, 0.16, 6)

    # bright motif
    motif = [392, 494, 587, 494, 440, 523, 659, 523]
    for i, start in enumerate(np.arange(0.0, DURATION, beat / 2)):
        env_tone(motif[i % len(motif)], start, 0.16, 0.07, 10)

    # scene impacts
    for hit in (0.0, 8.0, 20.0, 30.0, 38.0, 44.0, 52.0, 64.0, 78.0, 85.0):
        env_tone(48, hit, 0.4, 0.7, 7)
        env_tone(720, hit, 0.12, 0.12, 18)

    # whooshes
    for hit in (7.7, 19.7, 51.7, 63.7, 77.7, 84.7):
        i0 = int(hit * sr)
        length = int(0.28 * sr)
        tt = np.arange(length) / sr
        noise = np.random.default_rng(7).normal(0, 1, length) * np.linspace(0.0, 0.18, length)
        sweep = np.sin(2 * np.pi * (400 + 1800 * tt) * tt) * 0.08
        i1 = min(n, i0 + length)
        audio[i0:i1] += (noise + sweep)[: i1 - i0]

    # confirmation blips
    for hit in (24.6, 29.6, 37.4, 43.4, 51.2):
        env_tone(880, hit, 0.12, 0.12, 16)
        env_tone(1320, hit + 0.05, 0.1, 0.08, 18)

    peak = float(np.max(np.abs(audio))) or 1.0
    audio = audio * min(1.0, 0.84 / peak)
    stereo = np.column_stack((audio, audio * 0.96))
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(sr)
        handle.writeframes(pcm.tobytes())


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    audio_path = WORK / "soundtrack.wav"
    synth_audio(audio_path)
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(audio_path),
        "-c:v",
        "libopenh264",
        "-pix_fmt",
        "yuv420p",
        "-b:v",
        "10M",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(OUT),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for index in range(FPS * DURATION):
            frame = render_frame(index)
            proc.stdin.write(frame.tobytes())
            if index % 90 == 0:
                print(f"rendered {index}/{FPS * DURATION}", flush=True)
    finally:
        proc.stdin.close()
        code = proc.wait()
    if code != 0:
        raise SystemExit(code)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
