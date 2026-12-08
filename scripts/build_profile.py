#!/usr/bin/env python3
"""
Generates README.md and all profile SVGs (assets/hero.svg + project tiles).
Run from anywhere:
    python3 scripts/build_profile.py
Requires: pillow, numpy  (pip install pillow numpy)
"""
import base64
import html
import io
import math
import os
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
ASSETS_DIR = REPO_ROOT / "assets"
CACHE_DIR = SCRIPT_DIR / ".cache"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ config
# Edit numbers/copy here and re-run `python3 scripts/build_profile.py`
STATS = {
    "openclaude": "34.7k",
    "zero": "1.8k",
    "julia_elo": "3082 Elo",
}

FONT_URLS = {
    "geist-mono-500.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/geist-mono@5.2.5/files/geist-mono-latin-500-normal.woff2",
    "geist-mono-700.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/geist-mono@5.2.5/files/geist-mono-latin-700-normal.woff2",
    "geist-sans-500.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/geist-sans@5.2.5/files/geist-sans-latin-500-normal.woff2",
    "geist-sans-600.woff2": "https://cdn.jsdelivr.net/npm/@fontsource/geist-sans@5.2.5/files/geist-sans-latin-600-normal.woff2",
}

MEDIA_URLS = {
    "openclaude-wordmark.png": "https://raw.githubusercontent.com/Gitlawb/openclaude/main/docs/assets/openclaude-wordmark.png",
    "zero-logo.png": "https://raw.githubusercontent.com/Gitlawb/zero/main/docs/assets/zero-logo.png",
}


def cached_fetch(name: str, url: str) -> Path:
    dest = CACHE_DIR / name
    if not dest.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "anandh8x-profile-builder/1.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            dest.write_bytes(r.read())
    return dest


def b64_cached(name: str, url: str) -> str:
    return base64.b64encode(cached_fetch(name, url).read_bytes()).decode("ascii")


def pil_to_webp_b64(img: Image.Image, quality: int = 84) -> str:
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=quality, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


# ------------------------------------------------------------------ hero
def hopf_ring_frames(cols: int = 40, rows: int = 18, n_frames: int = 60):
    aspect = 0.6
    R_maj, R_min = 1.48, 0.46
    K1, K2 = 17.2, 7.2
    ramp = ".,-~:;=!*#$@"

    def norm(v):
        l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) or 1.0
        return (v[0] / l, v[1] / l, v[2] / l)

    pts = []
    for i in range(160):
        th = math.tau * i / 160
        ct, st = math.cos(th), math.sin(th)
        for j in range(44):
            ph = math.tau * j / 44
            cp, sp = math.cos(ph), math.sin(ph)
            r = R_maj + R_min * cp
            pts.append((r * ct - 0.68, r * st, R_min * sp, cp * ct, cp * st, sp))
    for i in range(160):
        th = math.tau * i / 160
        ct, st = math.cos(th), math.sin(th)
        for j in range(44):
            ph = math.tau * j / 44
            cp, sp = math.cos(ph), math.sin(ph)
            r = R_maj + R_min * cp
            pts.append((r * ct + 0.68, R_min * sp, r * st, cp * ct, sp, cp * st))

    lx, ly, lz = norm((-0.42, 0.78, -0.95))
    out = []

    for f in range(n_frames):
        A = (f / n_frames) * math.tau
        ay = A
        ax = 0.55 + 0.25 * math.sin(A)
        az = 0.30 * math.cos(A)
        cy, sy = math.cos(ay), math.sin(ay)
        cx, sx = math.cos(ax), math.sin(ax)
        cz, sz = math.cos(az), math.sin(az)

        zbuf = [0.0] * (cols * rows)
        chars = [" "] * (cols * rows)

        for x, y, z, nx, ny, nz in pts:
            x1 = x * cy + z * sy
            z1 = -x * sy + z * cy
            y2 = y * cx - z1 * sx
            z2 = y * sx + z1 * cx
            X = x1 * cz - y2 * sz
            Y = x1 * sz + y2 * cz
            Z = z2

            ooz = 1.0 / (Z + K2)
            col = int(round(cols / 2.0 + (K1 * X * ooz) / aspect))
            row = int(round(rows / 2.0 - K1 * Y * ooz))
            if 0 <= col < cols and 0 <= row < rows:
                k = row * cols + col
                if ooz > zbuf[k]:
                    zbuf[k] = ooz
                    nx1 = nx * cy + nz * sy
                    nz1 = -nx * sy + nz * cy
                    ny2 = ny * cx - nz1 * sx
                    nz2 = ny * sx + nz1 * cx
                    NX = nx1 * cz - ny2 * sz
                    NY = nx1 * sz + ny2 * cz
                    NZ = nz2
                    lum = NX * lx + NY * ly + NZ * lz
                    df = max(-0.16, min(0.16, -Z * 0.09))
                    v = min(1.0, max(0.0, ((lum + 1.0) / 2.0 + df)) ** 1.45)
                    chars[k] = ramp[min(len(ramp) - 1, int(v * len(ramp)))]

        out.append(["".join(chars[r * cols : (r + 1) * cols]) for r in range(rows)])
    return out


def tone_cls(ch: str) -> str:
    return "d" if ch in ".,-~" else ("m" if ch in ":;=!" else "h")


def frame_text(lines, size: float, cls: str, style: str = "") -> str:
    adv = size * 0.6
    parts = []
    for r, line in enumerate(lines):
        stripped = line.lstrip(" ")
        if not stripped.strip():
            continue
        lead = len(line) - len(stripped)
        s = stripped.rstrip(" ")
        runs, cur, buf = [], None, []
        for ch in s:
            t = cur if ch == " " else tone_cls(ch)
            if t != cur and buf:
                runs.append(f'<tspan class="{cur}">{html.escape("".join(buf))}</tspan>')
                buf = []
            cur = t
            buf.append(ch)
        if buf:
            runs.append(f'<tspan class="{cur}">{html.escape("".join(buf))}</tspan>')
        parts.append(f'<tspan x="{lead * adv:.1f}" y="{(r + 1) * size - 2:.1f}">{"".join(runs)}</tspan>')
    st = f' style="{style}"' if style else ""
    return f'<text class="{cls}"{st}>{"".join(parts)}</text>'


class Timeline:
    def __init__(self, duration: float):
        self.T = duration
        self.rules = []
        self.n = 0

    def anim(self, stops, extra: str = "") -> str:
        cid = f"a{self.n}"
        self.n += 1
        frames = []
        first, last = stops[0][1], stops[-1][1]
        if stops[0][0] > 0:
            body = ";".join(p for p in [f"opacity:{first['o']}" if "o" in first else "", f"transform:{first['t']}" if "t" in first else ""] if p)
            frames.append(f"0%{{{body}}}")
        for stop in stops:
            t, p = stop[0], stop[1]
            ease = stop[2] if len(stop) > 2 else ""
            body = ";".join(x for x in [f"opacity:{p['o']}" if "o" in p else "", f"transform:{p['t']}" if "t" in p else "", f"animation-timing-function:{ease}" if ease else ""] if x)
            frames.append(f"{t / self.T * 100:.3f}%{{{body}}}")
        end_body = ";".join(p for p in [f"opacity:{last['o']}" if "o" in last else "", f"transform:{last['t']}" if "t" in last else ""] if p)
        frames.append(f"100%{{{end_body}}}")
        self.rules.append(f"@keyframes {cid}{{{''.join(frames)}}}.{cid}{{animation:{cid} {self.T}s linear both;{extra}}}")
        return cid

    def css(self) -> str:
        return "".join(self.rules)


def build_hero(fonts: dict[str, str]):
    W, H, L, R, TOP = 846, 378, 5, 841, 30
    C = {"screen": "#0c0c0c", "bar": "#161616", "ink": "#ededed", "soft": "#a1a1a1", "dim": "#6b6b6b", "line": "#3a3a3a"}
    BOX = {"x": 24, "y": 46, "w": 798, "h": 248}
    DIV = 330
    ART_COLS, ART_ROWS, ART_SIZE, ART_FRAMES, ART_LOOP = 40, 18, 9.6, 60, 5.0

    tl = Timeline(4.4)
    show = lambda at, frm="translateY(4px)": tl.anim([[at, {"o": 0, "t": frm}, "cubic-bezier(.2,.8,.2,1)"], [at + 0.22, {"o": 1, "t": "none"}]])
    txt = lambda x, y, s, fill, size=13, extra="": f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}"{extra}>{html.escape(s)}</text>'

    frames = hopf_ring_frames(ART_COLS, ART_ROWS, ART_FRAMES)
    dt = ART_LOOP / ART_FRAMES
    art = "".join(frame_text(lines, ART_SIZE, "f" if i else "f f0", f"animation-delay:{-(ART_LOOP - i * dt):.3f}s") for i, lines in enumerate(frames))
    artW, artH = ART_COLS * ART_SIZE * 0.6, ART_ROWS * ART_SIZE
    cx, cy = W / 2.0, (H + 8) / 2.0
    slotX = BOX["x"] + (DIV - BOX["x"]) / 2.0 - artW / 2.0
    slotY = BOX["y"] + 40.0

    at = lambda x, y, s: f"translate({x:.1f}px,{y:.1f}px) scale({s})"
    centre = at(cx - artW * 1.75 / 2.0, cy - artH * 1.75 / 2.0, 1.75)
    deep = at(cx - artW * 0.04 / 2.0, cy - artH * 0.04 / 2.0, 0.04)
    land = at(slotX, slotY, 1)

    knot_cls = tl.anim(
        [
            [0.30, {"o": 0, "t": deep}, "cubic-bezier(.16,1,.3,1)"],
            [1.35, {"o": 1, "t": centre}],
            [2.45, {"o": 1, "t": centre}, "cubic-bezier(.7,0,.25,1)"],
            [3.20, {"o": 1, "t": land}],
        ],
        f"transform-origin:0 0;transform:{land}",
    )

    rnd = 7
    stars, star_css = [], []
    for i in range(84):
        rnd = (rnd * 16807) % 2147483647
        a = (rnd / 2147483647) * math.tau
        rnd = (rnd * 16807) % 2147483647
        reach = 360 + (rnd / 2147483647) * 260
        dx, dy = math.cos(a) * reach, math.sin(a) * reach * 0.62
        deg = round(math.degrees(math.atan2(dy, dx)))
        rnd = (rnd * 16807) % 2147483647
        dur = 0.45 + (rnd / 2147483647) * 0.50
        rnd = (rnd * 16807) % 2147483647
        delay = 0.05 + (rnd / 2147483647) * dur
        streak = i % 3 != 0
        ch = "-" if streak else ("*" if i % 9 == 0 else ("." if i % 2 == 0 else "+"))
        end_s = "scale(5,1.1)" if streak else "scale(2.4)"
        iters = max(1, math.ceil((2.4 - delay) / dur))
        star_css.append(
            f"@keyframes w{i}{{0%{{opacity:0;transform:translate({cx:.0f}px,{cy:.0f}px) rotate({deg}deg) scale(.3)}}30%{{opacity:1}}100%{{opacity:0;transform:translate({cx + dx:.0f}px,{cy + dy:.0f}px) rotate({deg}deg) {end_s}}}}}.w{i}{{animation:w{i} {dur:.2f}s cubic-bezier(.6,0,1,.5) {delay:.2f}s {iters} both}}"
        )
        stars.append(f'<text class="w{i}" font-size="14" text-anchor="middle" fill="{C["soft"] if i % 4 else C["ink"]}">{ch}</text>')

    warp_cls = tl.anim([[0, {"o": 1}], [2.15, {"o": 1}], [2.55, {"o": 0}]])
    chrome_cls = tl.anim([[2.25, {"o": 0}], [2.55, {"o": 1}]])

    ta_mid = ' text-anchor="middle"'
    ta_mid_b = ' text-anchor="middle" font-weight="700"'
    fw_b = ' font-weight="700"'
    dots = "".join(f'<circle cx="{L + 20 + i * 18}" cy="15" r="5.5" fill="#3a3a3a"/>' for i in range(3))
    titlebar = f'<g class="{chrome_cls}"><path d="M{L} 12a12 12 0 0 1 12-12h{R - L - 24}a12 12 0 0 1 12 12v{TOP - 12}H{L}z" fill="{C["bar"]}"/>{dots}{txt(W / 2, 19.5, "~/anandh8x", C["dim"], 12, ta_mid)}</g>'

    label = "anandh8x"
    labelW = len(label) * 13 * 0.6 + 14
    panel = (
        f'<rect x="{BOX["x"]}" y="{BOX["y"]}" width="{BOX["w"]}" height="{BOX["h"]}" rx="8" fill="none" stroke="{C["line"]}" stroke-width="1.2" pathLength="1" class="dr"/>'
        f'<g class="{show(2.90, "none")}"><rect x="{BOX["x"] + 14}" y="{BOX["y"] - 8}" width="{labelW:.1f}" height="16" fill="{C["screen"]}"/>{txt(BOX["x"] + 21, BOX["y"] + 4.5, label, C["soft"], 13)}</g>'
        f'<path d="M{DIV} {BOX["y"] + 22}V{BOX["y"] + BOX["h"] - 22}" stroke="{C["line"]}" stroke-width="1.2" class="{show(2.95, "scaleY(0)")}" style="transform-origin:{DIV}px {BOX["y"] + BOX["h"] / 2:.1f}px"/>'
    )

    leftMid = BOX["x"] + (DIV - BOX["x"]) / 2.0
    left = (
        f'<g class="{show(3.20)}">{txt(leftMid, BOX["y"] + 30, "Anandhan", C["ink"], 14.5, ta_mid_b)}</g>'
        f'<g class="{show(3.30)}">{txt(leftMid, BOX["y"] + BOX["h"] - 18, "19 | oss dev", C["dim"], 12.5, ta_mid)}</g>'
    )

    RX = DIV + 24
    rows = [
        ("About", "h"),
        ("Builds open-source coding agents.", "b"),
        ("Interested in compact ML, engines, and systems.", "b"),
        (None, "rule"),
        ("Stack", "h"),
        ("Rust · Go · TypeScript · Python", "s"),
        (None, "gap"),
        ("Elsewhere", "h"),
        ("x.com/anandh8x", "s"),
    ]
    y, right_parts = BOX["y"] + 34, []
    for i, (s, kind) in enumerate(rows):
        if kind == "rule":
            right_parts.append(f'<path d="M{RX} {y - 8}H{BOX["x"] + BOX["w"] - 24}" stroke="{C["line"]}" stroke-width="1" class="{show(3.15 + i * 0.05, "scaleX(0)")}" style="transform-origin:{RX}px 0"/>')
            y += 20
        elif kind == "gap":
            y += 6
        elif kind == "h":
            right_parts.append(f'<g class="{show(3.15 + i * 0.05)}">{txt(RX, y, s, C["ink"], 13, fw_b)}</g>')
            y += 22
        else:
            right_parts.append(f'<g class="{show(3.15 + i * 0.05)}">{txt(RX, y, s, C["soft"], 13)}</g>')
            y += 22

    prompt = (
        f'<g class="{show(3.65)}">'
        f'<rect x="{BOX["x"]}" y="308" width="{BOX["w"]}" height="38" rx="6" fill="none" stroke="#575757" stroke-width="1.2"/>'
        f'{txt(BOX["x"] + 14, 332, ">", C["ink"], 13.5)}'
        f'<rect x="{BOX["x"] + 32}" y="320" width="8.1" height="16" fill="{C["ink"]}" class="bl"/>'
        f"</g>"
        f'<g class="{show(3.85)}">{txt(BOX["x"] + 14, 364, "? for shortcuts", C["dim"], 12)}</g>'
    )

    step = 100.0 / ART_FRAMES
    css = (
        f"@font-face{{font-family:GM;font-weight:500;src:url(data:font/woff2;base64,{fonts['geist-mono-500.woff2']}) format('woff2')}}"
        f"@font-face{{font-family:GM;font-weight:700;src:url(data:font/woff2;base64,{fonts['geist-mono-700.woff2']}) format('woff2')}}"
        f"text{{font-family:GM,ui-monospace,Menlo,Consolas,monospace}}"
        f".art text{{font-size:{ART_SIZE}px;white-space:pre}}"
        f".d{{fill:#4c4c4c}}.m{{fill:#969696}}.h{{fill:#ededed}}"
        f"@keyframes f{{0%,{step:.3f}%{{opacity:1}}{step + 0.01:.3f}%,100%{{opacity:0}}}}"
        f".f{{opacity:0;animation:f {ART_LOOP}s linear infinite}}.f0{{opacity:1}}"
        f".{warp_cls}{{opacity:0}}"
        f"@keyframes dr{{0%,56%{{stroke-dashoffset:1}}72%,100%{{stroke-dashoffset:0}}}}"
        f".dr{{stroke-dasharray:1;stroke-dashoffset:0;animation:dr 4.4s cubic-bezier(.3,.1,.2,1) both}}"
        f"@keyframes bl{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}"
        f".bl{{animation:bl 1.05s steps(1) infinite}}"
        f"{tl.css()}{''.join(star_css)}"
        f"@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important}}.{warp_cls}{{opacity:0!important}}.{knot_cls}{{opacity:1!important;transform:{land}!important}}.f0{{opacity:1!important}}.dr{{stroke-dashoffset:0!important}}g{{opacity:1!important;transform:none!important}}}}"
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
        f'aria-label="A terminal styled like a coding agent CLI for Anandhan (@anandh8x), 19, open-source developer building coding agents and compact ML engines.">'
        f"<title>Anandhan</title>"
        f'<defs><clipPath id="sc"><rect x="{L}" y="0" width="{R - L}" height="{H - 4}" rx="12"/></clipPath></defs>'
        f"<style>{css}</style>"
        f'<rect x="{L}" y="0" width="{R - L}" height="{H - 4}" rx="12" fill="{C["screen"]}"/>'
        f'<g clip-path="url(#sc)">'
        f'<g class="{warp_cls}">{"".join(stars)}</g>'
        f"{titlebar}{panel}"
        f'<g class="{knot_cls}"><g class="art">{art}</g></g>'
        f'{left}{"".join(right_parts)}{prompt}'
        f"</g></svg>"
    )
    out = ASSETS_DIR / "hero.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Wrote {out.name} ({len(svg) // 1024} KB)")


# ------------------------------------------------------------------ tiles
def star_poly(x: float, y: float, r: float = 5.6, fill: str = "#ffffff") -> str:
    pts = []
    for i in range(10):
        a = -math.pi / 2.0 + i * math.pi / 5.0
        q = r * 0.45 if i % 2 else r
        pts.append(f"{x + q * math.cos(a):.2f},{y + q * math.sin(a):.2f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def make_tile(fonts, w, h, plate, name, desc, art_html, extra_css="", right_star="", right_bold="", sub_right="", big=True):
    gx, tw, th = 5, w - 10, h - 4
    ih = th - plate
    name_sz = 21 if big else 16.5
    desc_sz = 13.5 if big else 12.5
    pad = 16 if big else 13
    y1, y2, rx = ih + (26 if big else 22), ih + (45 if big else 40), tw - pad

    side = ""
    if right_star:
        est_w = sum(11.3 if c.isdigit() else 5.8 if c == "." else 10.6 for c in right_star)
        side += f'<text x="{rx}" y="{y1 - 0.5}" text-anchor="end" class="gsb" font-size="{name_sz - 3}" fill="#ffffff">{html.escape(right_star)}</text>' + star_poly(rx - est_w - 11, y1 - 6.0, 5.6, "#ffffff")
    elif right_bold:
        side += f'<text x="{rx}" y="{y1 - 0.5}" text-anchor="end" class="gsb" font-size="{name_sz - 3}" fill="#ffffff">{html.escape(right_bold)}</text>'
    if sub_right:
        side += f'<text x="{rx}" y="{y2}" text-anchor="end" class="gs" font-size="{desc_sz}" fill="#a3a3a3">{html.escape(sub_right)}</text>'

    css = (
        f"@font-face{{font-family:GS;font-weight:500;src:url(data:font/woff2;base64,{fonts['geist-sans-500.woff2']}) format('woff2')}}"
        f"@font-face{{font-family:GS;font-weight:600;src:url(data:font/woff2;base64,{fonts['geist-sans-600.woff2']}) format('woff2')}}"
        f".gs{{font-family:GS,-apple-system,BlinkMacSystemFont,Inter,sans-serif;font-weight:500}}"
        f".gsb{{font-family:GS,-apple-system,BlinkMacSystemFont,Inter,sans-serif;font-weight:600}}"
        f"{extra_css}"
        f"@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important}}}}"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(name)}: {html.escape(desc)}">'
        f"<title>{html.escape(name)}: {html.escape(desc)}</title>"
        f'<defs><clipPath id="c"><rect width="{tw}" height="{th}" rx="14"/></clipPath></defs>'
        f"<style>{css}</style>"
        f'<g transform="translate({gx} 0)" clip-path="url(#c)">'
        f'<rect width="{tw}" height="{th}" fill="#0e0e0e"/>{art_html}'
        f'<text x="{pad}" y="{y1}" class="gsb" font-size="{name_sz}" fill="#ffffff" letter-spacing="-0.25">{html.escape(name)}</text>'
        f'<text x="{pad}" y="{y2}" class="gs" font-size="{desc_sz}" fill="#a3a3a3">{html.escape(desc)}</text>'
        f"{side}</g></svg>"
    )


def render_mandelbrot_bg(w: int, h: int) -> str:
    xs = np.linspace(-0.785, -0.705, w, dtype=np.float64)
    ys = np.linspace(0.085, 0.145, h, dtype=np.float64)
    C = xs[None, :] + 1j * ys[:, None]
    Z = np.zeros_like(C)
    smooth = np.zeros((h, w), dtype=np.float32)
    mask = np.ones((h, w), dtype=bool)
    max_iter = 96
    for i in range(max_iter):
        Z[mask] = Z[mask] * Z[mask] + C[mask]
        mag2 = Z.real * Z.real + Z.imag * Z.imag
        escaped = mask & (mag2 > 16.0)
        if np.any(escaped):
            nu = i + 1.0 - np.log2(np.log(np.sqrt(mag2[escaped])) / np.log(2.0) + 1e-9)
            smooth[escaped] = nu / max_iter
            mask[escaped] = False
    fil = np.power(np.clip(smooth * 2.4, 0.0, 1.0), 1.65)
    x_fade = np.clip(1.25 - np.linspace(0.0, 1.25, w), 0.0, 1.0)[None, :]
    y_fade = np.sin(np.linspace(0.0, math.pi, h))[:, None] ** 0.35
    glow = fil * x_fade * y_fade
    rgb = np.stack([12.0 + glow * 42.0, 12.0 + glow * 64.0, 13.0 + glow * 34.0], axis=-1)
    return pil_to_webp_b64(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), quality=84)


def chess_piece_svg(kind: str, white: bool, cx: float, cy: float, size: float = 18.0) -> str:
    fill = "#ffffff" if white else "#141619"
    stroke = "#1c1f24" if white else "#0a0b0d"
    sw = "1.25" if white else "0.9"
    s = size / 24.0
    shapes = {
        "K": '<path d="M12 3v3.5M10.2 4.7h3.6M8.2 18.5h7.6l1.3-7.2c.3-1.8-1-3.1-2.5-3.1-1.1 0-2 .6-2.6 1.5-.6-.9-1.5-1.5-2.6-1.5-1.5 0-2.8 1.3-2.5 3.1l1.3 7.2zM7 20.5h10v-1.8H7z"/>',
        "R": '<path d="M7 5h2.2v2.2h1.7V5h2.2v2.2h1.7V5H17v4.2l-1.6 1.5v6.8l1.6 1.3v1.8H7v-1.8l1.6-1.3v-6.8L7 9.2z"/>',
        "N": '<path d="M7.2 20.5h10v-2l-1.5-1.2c.7-2.8.8-6.4-1.3-9.2-.7-.9-1.8-1.8-3.1-2.2l-.8-1.4-1.3 1.4-2.8 2.9 1.3 1.7 2.2-.8-.6 2.1c-1.4 1.3-2.1 3.3-2.1 5.6v3.1z"/>',
        "P": '<path d="M12 6.2a2.7 2.7 0 1 0 0 5.4 2.7 2.7 0 0 0 0-5.4zM9.2 13h5.6l1.4 5.5H7.8zM7.2 20.5h9.6v-1.7H7.2z"/>',
    }
    return f'<g transform="translate({cx - 12 * s:.1f} {cy - 12 * s:.1f}) scale({s:.3f})" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round">{shapes[kind]}</g>'


def build_tiles(fonts: dict[str, str]):
    # 1. Julia flagship tile (846x286)
    JW, JH, JPLATE = 846, 286, 60
    iw, ih = JW - 10, JH - 4 - JPLATE
    mandel_uri = render_mandelbrot_bg(iw, ih)

    sq, bx, by = 23.0, 602.0, 15.0
    files = "hgfedcba"
    cell_xy = lambda sq_name: (bx + files.index(sq_name[0]) * sq, by + (int(sq_name[1]) - 1) * sq)

    squares = [
        f'<rect x="{bx + c * sq:.1f}" y="{by + r * sq:.1f}" width="{sq:.1f}" height="{sq:.1f}" fill="{"#d8dcc8" if (r + c) % 2 == 0 else "#6b8a54"}"/>'
        for r in range(8)
        for c in range(8)
    ]
    kd4_x, kd4_y = cell_xy("d4")
    rb4_x, rb4_y = cell_xy("b4")
    rb7_x, rb7_y = cell_xy("b7")
    rh2_x, rh2_y = cell_xy("h2")
    rh6_x, rh6_y = cell_xy("h6")

    static_pieces = [("K", True, "d4"), ("P", True, "d3"), ("P", True, "a4"), ("N", True, "f8"), ("K", False, "d6"), ("N", False, "d5"), ("P", False, "b3"), ("P", False, "f5"), ("P", False, "a5"), ("P", False, "g6")]
    pieces_svg = "".join(chess_piece_svg(k, w, cell_xy(s)[0] + sq / 2, cell_xy(s)[1] + sq / 2, sq * 0.86) for k, w, s in static_pieces)
    wr_dx, wr_dy = rh6_x - rh2_x, rh6_y - rh2_y
    br_dx, br_dy = rb4_x - rb7_x, rb4_y - rb7_y
    wr_svg = f'<g class="wr">{chess_piece_svg("R", True, rh2_x + sq / 2, rh2_y + sq / 2, sq * 0.86)}</g>'
    br_svg = f'<g class="br">{chess_piece_svg("R", False, rb7_x + sq / 2, rb7_y + sq / 2, sq * 0.86)}</g>'

    j_css = (
        f"@keyframes wrMove{{0%,18%{{transform:translate(0,0)}}32%,92%{{transform:translate({wr_dx:.1f}px,{wr_dy:.1f}px)}}100%{{transform:translate(0,0)}}}}"
        f"@keyframes brMove{{0%,44%{{transform:translate(0,0)}}58%,92%{{transform:translate({br_dx:.1f}px,{br_dy:.1f}px)}}100%{{transform:translate(0,0)}}}}"
        f"@keyframes mateGlow{{0%,56%{{opacity:0}}61%,91%{{opacity:1}}96%,100%{{opacity:0}}}}"
        f".wr{{transform:translate({wr_dx:.1f}px,{wr_dy:.1f}px);animation:wrMove 5.6s cubic-bezier(.4,0,.2,1) infinite}}"
        f".br{{transform:translate({br_dx:.1f}px,{br_dy:.1f}px);animation:brMove 5.6s cubic-bezier(.4,0,.2,1) infinite}}"
        f".mate{{opacity:1;animation:mateGlow 5.6s ease-in-out infinite}}"
        f"@font-face{{font-family:GM;font-weight:500;src:url(data:font/woff2;base64,{fonts['geist-mono-500.woff2']}) format('woff2')}}"
        f".gm{{font-family:GM,ui-monospace,Menlo,monospace;font-weight:500}}"
    )
    j_art = f'''
    <image href="{mandel_uri}" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMid slice"/>
    <text x="28" y="54" class="gm" font-size="11" fill="#828d82">julia_984b.jnet · mandelbrot-seeded neural net</text>
    <text x="26" y="108" class="gsb" font-size="40" fill="#ffffff" letter-spacing="-1.4">984 bytes.</text>
    <text x="26" y="152" class="gsb" font-size="40" fill="#9bd654" letter-spacing="-1.4">3,082 Elo.</text>
    <text x="28" y="184" class="gs" font-size="13.5" fill="#a3a3a3">Checkmates Stockfish 19 (3100) · 95,000x smaller model</text>
    <g>
      <rect x="{bx - 2:.1f}" y="{by - 2:.1f}" width="{sq * 8 + 4:.1f}" height="{sq * 8 + 4:.1f}" rx="7" fill="#0d0f12" stroke="#2f352c" stroke-width="1"/>
      <defs><clipPath id="bc"><rect x="{bx:.1f}" y="{by:.1f}" width="{sq * 8:.1f}" height="{sq * 8:.1f}" rx="5"/></clipPath></defs>
      <g clip-path="url(#bc)">
        {"".join(squares)}
        <rect x="{rb4_x:.1f}" y="{rb4_y:.1f}" width="{sq:.1f}" height="{sq:.1f}" fill="#d4e157" fill-opacity="0.72" class="mate"/>
        <rect x="{kd4_x:.1f}" y="{kd4_y:.1f}" width="{sq:.1f}" height="{sq:.1f}" fill="#d9423a" fill-opacity="0.88" class="mate"/>
        {pieces_svg}{wr_svg}{br_svg}
      </g>
      <text x="{bx + sq * 4:.1f}" y="{by + sq * 8 + 14:.1f}" text-anchor="middle" class="gm" font-size="9.5" fill="#6f756e">stockfish 19 (3100) vs julia 1.0 (984 B)</text>
    </g>
    <line x1="0" y1="{ih}" x2="{iw}" y2="{ih}" stroke="#1c1c1c" stroke-width="1"/>
    '''
    julia_svg = make_tile(fonts, JW, JH, JPLATE, "Julia", "984-byte neural chess engine in Rust, no PSTs or hardcoded weights", j_art, extra_css=j_css, right_bold=STATS["julia_elo"], sub_right="984 bytes · Rust", big=True)
    (ASSETS_DIR / "tile-julia.svg").write_text(julia_svg, encoding="utf-8")
    print(f"Wrote tile-julia.svg ({len(julia_svg) // 1024} KB)")

    # 2. OpenClaude + Zero (423x192 each)
    BW, BH, BPLATE = 423, 192, 58
    b_iw, b_ih = BW - 10, BH - 4 - BPLATE

    def logo_tile(fname, url, scale_w, title, desc, stars, sub):
        logo = Image.open(cached_fetch(fname, url)).convert("RGBA")
        bg_col = logo.convert("RGB").getpixel((2, 2))
        canvas = Image.new("RGB", (b_iw * 2, b_ih * 2), bg_col)
        lw = int(b_iw * 2 * scale_w)
        lh = int(round(logo.height * lw / logo.width))
        res = logo.resize((lw, lh), Image.Resampling.LANCZOS)
        canvas.paste(res, ((b_iw * 2 - lw) // 2, (b_ih * 2 - lh) // 2), res)
        art = f'<image href="{pil_to_webp_b64(canvas, 86)}" width="{b_iw}" height="{b_ih}" preserveAspectRatio="xMidYMid slice"/>'
        return make_tile(fonts, BW, BH, BPLATE, title, desc, art, right_star=stars, sub_right=sub, big=True)

    oc_svg = logo_tile("openclaude-wordmark.png", MEDIA_URLS["openclaude-wordmark.png"], 0.78, "OpenClaude", "Open-source coding agent CLI", STATS["openclaude"], "contributor · TS")
    (ASSETS_DIR / "tile-openclaude.svg").write_text(oc_svg, encoding="utf-8")
    print(f"Wrote tile-openclaude.svg ({len(oc_svg) // 1024} KB)")

    z_svg = logo_tile("zero-logo.png", MEDIA_URLS["zero-logo.png"], 0.56, "Zero", "A terminal coding agent you own", STATS["zero"], "contributor · Go")
    (ASSETS_DIR / "tile-zero.svg").write_text(z_svg, encoding="utf-8")
    print(f"Wrote tile-zero.svg ({len(z_svg) // 1024} KB)")


def build_readme():
    readme = """<img src="assets/hero.svg" width="100%" alt="A terminal styled like a coding agent CLI for Anandhan (@anandh8x), 19, open-source developer building coding agents and compact ML engines.">

<p align="center"><a href="https://x.com/anandh8x">@anandh8x</a> &nbsp;·&nbsp; <a href="https://github.com/anandh8x?tab=repositories">repositories</a> &nbsp;·&nbsp; <a href="https://github.com/Gitlawb">gitlawb</a></p>

<p align="center"><a href="https://github.com/anandh8x/julia"><img src="assets/tile-julia.svg" width="846" alt="Julia: A 984-byte neural chess engine in Rust reaching 3082 Elo vs Stockfish 19."></a><a href="https://github.com/Gitlawb/openclaude"><img src="assets/tile-openclaude.svg" width="423" alt="OpenClaude: open-source coding agent CLI in TypeScript."></a><a href="https://github.com/Gitlawb/zero"><img src="assets/tile-zero.svg" width="423" alt="Zero: a terminal coding agent you own in Go."></a></p>
"""
    (REPO_ROOT / "README.md").write_text(readme, encoding="utf-8")
    print("Wrote README.md")


def main():
    fonts = {name: b64_cached(name, url) for name, url in FONT_URLS.items()}
    build_hero(fonts)
    build_tiles(fonts)
    build_readme()


if __name__ == "__main__":
    main()
