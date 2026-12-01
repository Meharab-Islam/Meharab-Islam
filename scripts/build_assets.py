#!/usr/bin/env python3
"""Draws the profile images (assets/*.svg). Text is converted to outlines with the fonts in scripts/fonts, so the images
look the same on every device.

    pip install fonttools
    python3 scripts/build_assets.py

Design: a broadcast-monitor hero (title-safe guides, an on-air lower third, colour bars) and quiet, typeset
diagrams. Type: Barlow Condensed for display, IBM Plex Sans for text. One accent colour (signal blue); red is used
once, for the "open to work" tally.
"""
import os
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "..", "assets")


class Font:
    def __init__(self, filename):
        self.f = TTFont(os.path.join(FONTS, filename))
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm
        self.hmtx = self.f["hmtx"]

    def _glyph(self, ch):
        return self.cmap.get(ord(ch)) or ".notdef"

    def width(self, text, size, track=0.0):
        return sum(self.hmtx[self._glyph(c)][0] for c in text) * size / self.upm + track * size * len(text)

    def path(self, text, x, y, size, fill, anchor="start", track=0.0, opacity=None):
        s = size / self.upm
        w = self.width(text, size, track)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        parts, cx = [], x
        for ch in text:
            g = self._glyph(ch)
            pen = SVGPathPen(self.gs, ntos=lambda v: f"{v:.1f}")
            self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
            cmd = pen.getCommands()
            if cmd:
                parts.append(cmd)
            cx += self.hmtx[g][0] * s + track * size
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        return f'<path fill="{fill}"{op} d="{" ".join(parts)}"/>'

    def wrap(self, text, size, maxw):
        lines, cur = [], ""
        for word in text.split():
            trial = (cur + " " + word).strip()
            if self.width(trial, size) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


DISPLAY_BOLD = Font("BarlowCondensed-Bold.ttf")
DISPLAY = Font("BarlowCondensed-SemiBold.ttf")
TEXT = Font("IBMPlexSans-Regular.ttf")
TEXT_MED = Font("IBMPlexSans-Medium.ttf")
TEXT_SEMI = Font("IBMPlexSans-SemiBold.ttf")

# ---- palette
SIGNAL = "#2340E8"  # hero field
INK = "#0F1B4C"
WHITE = "#FFFFFF"
TALLY = "#FF3B30"
BARS = ["#D9D9D9", "#E3D640", "#3FC8D0", "#3AB255", "#C24DC4", "#E5382E", "#141C7A"]  # SMPTE order

THEMES = {
    "light": dict(ink="#0F1B4C", muted="#56627F", line="#BAC3DA", accent="#2340E8", soft="#EEF1FB"),
    "dark": dict(ink="#E9EDFA", muted="#9BA7C7", line="#38446B", accent="#8AA0FF", soft="#141B33"),
}


def save(name, w, h, body, title):
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">\n'
        f"<title>{escape(title)}</title>\n{body}\n</svg>\n"
    )
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(svg)


# ------------------------------------------------------------------ hero
def hero():
    W, H = 1200, 480
    parts = [f'<rect width="{W}" height="{H}" fill="{SIGNAL}"/>']
    # broadcast safe-area guides: action safe and title safe
    parts.append(f'<rect x="24.5" y="24.5" width="{W-49}" height="{H-62}" fill="none" stroke="{WHITE}" stroke-opacity="0.16"/>')
    parts.append(f'<rect x="64.5" y="56.5" width="{W-129}" height="{H-126}" fill="none" stroke="{WHITE}" stroke-opacity="0.30"/>')
    # availability tally and location
    parts.append(f'<circle cx="100" cy="102" r="7" fill="{TALLY}"/>')
    parts.append(TEXT_MED.path("Open to work", 120, 109, 20, WHITE))
    parts.append(TEXT.path("Rajshahi, Bangladesh", W - 96, 109, 20, WHITE, anchor="end", opacity=0.85))
    # name
    parts.append(DISPLAY_BOLD.path("Meharab Islam Nibir", 92, 254, 132, WHITE, track=-0.004))
    # on-air lower third (slides in once)
    strap = "Flutter developer. Go and Node.js backends."
    sw = TEXT_SEMI.width(strap, 28) + 96 + 40
    parts.append(
        f'<g><animateTransform attributeName="transform" type="translate" values="-{sw:.0f} 0;0 0" keyTimes="0;1" dur="0.85s" begin="0.2s" fill="freeze" calcMode="spline" keySplines="0.16 1 0.3 1"/>'
        f'<rect x="0" y="296" width="{sw:.0f}" height="62" fill="{WHITE}"/>'
        f'<rect x="{sw-8:.0f}" y="296" width="8" height="62" fill="{INK}"/>'
        f'{TEXT_SEMI.path(strap, 96, 336, 28, INK)}</g>'
    )
    parts.append(
        TEXT.path("6+ years building mobile apps, realtime backends and live-streaming infrastructure.", 96, 398, 21, WHITE, opacity=0.92)
    )
    # colour bars
    bw = W / len(BARS)
    for i, c in enumerate(BARS):
        parts.append(f'<rect x="{i*bw:.1f}" y="{H-16}" width="{bw+0.5:.1f}" height="16" fill="{c}"/>')
    save("hero.svg", W, H, "\n".join(parts), "Meharab Islam Nibir. Flutter developer, Go and Node.js backends. Open to work. Rajshahi, Bangladesh.")


# ------------------------------------------------------------------ OmniCast diagram
def arrow(x1, y1, x2, y2, color, both=True):
    parts = [f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.6"/>']
    def head(x, y, direction):
        d = 8 * direction
        return f'<path d="M{x} {y} l{-d} -5 v10 z" fill="{color}"/>'
    parts.append(head(x2, y2, 1 if x2 > x1 else -1))
    if both:
        parts.append(head(x1, y1, -1 if x2 > x1 else 1))
    return "".join(parts)


def omnicast(theme):
    t = THEMES[theme]
    W, H = 1000, 424
    p = []
    p.append(DISPLAY_BOLD.path("OmniCast", 0, 46, 48, t["ink"]))
    intro = "A live-streaming platform I build end to end: the engine, the SDKs and the portal. An app connects with three values: the engine URL, an API key and an API secret."
    for i, ln in enumerate(TEXT.wrap(intro, 17.5, 780)):
        p.append(TEXT.path(ln, 0, 82 + i * 26, 17.5, t["muted"]))

    def box(x, y, w, h, title, sub, strong=False):
        stroke = t["accent"] if strong else t["line"]
        sw = 2.4 if strong else 1.5
        out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{t["soft"]}" stroke="{stroke}" stroke-width="{sw}"/>'
        out += DISPLAY.path(title, x + 18, y + 31, 25, t["ink"])
        for i, ln in enumerate(TEXT.wrap(sub, 14.5, w - 36)):
            out += TEXT.path(ln, x + 18, y + 54 + i * 19, 14.5, t["muted"])
        return out

    y0 = 150
    # apps
    ax, aw = 0, 210
    p.append(box(ax, y0, aw, 72, "Flutter SDK", "Flutter-Omnicast-Client"))
    p.append(box(ax, y0 + 92, aw, 72, "Web SDK", "TypeScript, no build step"))
    p.append(box(ax, y0 + 184, aw, 72, "React SDK", "Hooks and components"))
    # engine
    ex, ew, ey, eh = 360, 320, y0, 256
    p.append(f'<rect x="{ex}" y="{ey}" width="{ew}" height="{eh}" rx="3" fill="{t["soft"]}" stroke="{t["accent"]}" stroke-width="2.6"/>')
    p.append(DISPLAY_BOLD.path("Omnicast-Engine", ex + 22, ey + 44, 36, t["ink"]))
    p.append(TEXT_MED.path("Go and Pion WebRTC SFU", ex + 22, ey + 72, 16, t["accent"]))
    p.append(f'<line x1="{ex+22}" y1="{ey+92}" x2="{ex+ew-22}" y2="{ey+92}" stroke="{t["line"]}"/>')
    for i, item in enumerate(
        ["Simulcast, quality chosen per viewer", "Co-hosting stage and PK battles", "Gifts credited by your backend", "Session resume on network switch", "Multi-tenant projects, Redis, TURN"]
    ):
        yy = ey + 124 + i * 27
        p.append(f'<rect x="{ex+22}" y="{yy-9}" width="7" height="7" fill="{t["accent"]}"/>')
        p.append(TEXT.path(item, ex + 40, yy, 15.5, t["ink"]))
    # right column
    cx, cw = 790, 210
    p.append(box(cx, y0, cw, 100, "Your backend", "Node.js, Python and Laravel SDKs"))
    p.append(box(cx, y0 + 156, cw, 100, "Omnicast-SAAS", "Next.js and Go: portal, superadmin, usage"))
    # connectors
    for yc in (y0 + 36, y0 + 128, y0 + 220):
        p.append(arrow(ax + aw, yc, ex, yc, t["accent"]))
    p.append(arrow(ex + ew, y0 + 50, cx, y0 + 50, t["accent"]))
    p.append(arrow(ex + ew, y0 + 206, cx, y0 + 206, t["accent"], both=False))
    # connector labels
    for i, ln in enumerate(["WebRTC and", "WebSocket"]):
        p.append(TEXT.path(ln, (ax + aw + ex) / 2, y0 + 118 - 36 + i * 0 - 0 + (i * 17) - 22 + 22, 13.5, t["muted"], anchor="middle"))
    for i, ln in enumerate(["REST and", "webhooks"]):
        p.append(TEXT.path(ln, (ex + ew + cx) / 2, y0 + 30 + i * 17 - 6, 13.5, t["muted"], anchor="middle"))
    for i, ln in enumerate(["Admin", "API"]):
        p.append(TEXT.path(ln, (ex + ew + cx) / 2, y0 + 186 + i * 17 - 6, 13.5, t["muted"], anchor="middle"))
    save(f"omnicast-{theme}.svg", W, H, "\n".join(p), "OmniCast architecture: Flutter, Web and React SDKs connect to Omnicast-Engine over WebRTC and WebSocket. A backend with Node.js, Python or Laravel SDKs uses REST and webhooks. Omnicast-SAAS manages the engine through its admin API.")


# ------------------------------------------------------------------ stack sheet
ROWS = [
    ("Mobile", ["Flutter", "Dart"], ["Riverpod", "BLoC", "Provider", "GetX", "Firebase (Auth, FCM, Crashlytics)", "Flame"]),
    ("Backend", ["Go", "Node.js"], ["Fiber", "fasthttp", "pgx", "Express", "Prisma", "REST", "WebSockets", "Webhooks", "JWT"]),
    ("Realtime", ["WebRTC with Pion (SFU)"], ["LiveKit", "Agora", "Socket.IO", "Simulcast", "TURN and STUN"]),
    ("Data", ["PostgreSQL", "Redis"], ["MySQL", "SQLite"]),
    ("Web", ["Next.js", "React", "TypeScript"], ["Tailwind", "Redux Toolkit", "Vite"]),
    ("Also know", [], ["Python (Django REST)", "Laravel and PHP", "Data science basics"]),
    ("Tools", [], ["Docker", "Caddy", "Git and GitHub", "Android Studio", "Xcode", "VS Code", "Postman", "Figma", "After Effects", "ngrok"]),
]


def stack(theme):
    t = THEMES[theme]
    W = 1000
    x0, maxx, size, lead = 190, 1000, 17, 30
    y = 6
    p = []
    for label, strong, rest in ROWS:
        words = [(w, True) for w in strong] + [(w, False) for w in rest]
        # flow
        lines, cur, curw = [], [], 0.0
        for w, s in words:
            f = TEXT_MED if s else TEXT
            ww = f.width(w, size) + (TEXT.width(", ", size) if cur else 0)
            if cur and x0 + curw + ww > maxx:
                lines.append(cur)
                cur, curw = [], 0.0
                ww = f.width(w, size)
            cur.append((w, s, curw + (TEXT.width(", ", size) if cur else 0)))
            curw += ww
        if cur:
            lines.append(cur)
        rowh = 24 + len(lines) * lead
        p.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{t["line"]}"/>')
        p.append(DISPLAY.path(label, 0, y + 38, 27, t["ink"]))
        for li, ln in enumerate(lines):
            by = y + 36 + li * lead
            for wi, (w, s, off) in enumerate(ln):
                f = TEXT_MED if s else TEXT
                col = t["ink"] if s else t["muted"]
                if wi > 0:
                    p.append(TEXT.path(",", x0 + off - TEXT.width(", ", size), by, size, t["muted"]))
                p.append(f.path(w, x0 + off, by, size, col))
        y += rowh + 8
    p.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{t["line"]}"/>')
    p.append(TEXT.path("Heavier type marks my main tools.", 0, y + 30, 14.5, t["muted"]))
    save(f"stack-{theme}.svg", W, y + 46, "\n".join(p), "Tech stack. Mobile: Flutter, Dart. Backend: Go, Node.js. Realtime: WebRTC with Pion. Data: PostgreSQL, Redis. Web: Next.js, React, TypeScript. Also: Python, Laravel.")


def bars():
    W, H = 1200, 10
    bw = W / len(BARS)
    body = "".join(f'<rect x="{i*bw:.1f}" y="0" width="{bw+0.5:.1f}" height="{H}" fill="{c}"/>' for i, c in enumerate(BARS))
    save("bars.svg", W, H, body, "Colour bars")


if __name__ == "__main__":
    hero()
    bars()
    for th in THEMES:
        omnicast(th)
        stack(th)
    print("assets written to", os.path.abspath(OUT))
