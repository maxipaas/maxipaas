"""Generates the dark SVG panels for the GitHub profile README."""
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

W = 1000
BG = "#0a0e14"
BORDER = "#1c2430"
TEXT = "#e6edf3"
MUTED = "#7d8590"
DIM = "#4d5866"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
CW = 0.6  # monospace advance per em; textLength forces it in every font


def mono(x, y, s, size, fill, extra=""):
    """Monospace text pinned to an exact width via textLength."""
    length = len(s) * size * CW
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" '
            f'textLength="{length:.1f}" lengthAdjust="spacingAndGlyphs" {extra}>{escape(s)}</text>')


def frame(h, body, defs="", style=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" viewBox="0 0 {W} {h}">
<defs>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#161d27"/></pattern>
  <clipPath id="panel"><rect x="1" y="1" width="{W-2}" height="{h-2}" rx="18"/></clipPath>
  {defs}
</defs>
<style>{style}</style>
<g clip-path="url(#panel)">
  <rect width="{W}" height="{h}" fill="{BG}"/>
  <rect width="{W}" height="{h}" fill="url(#dots)"/>
  {body}
</g>
<rect x="1" y="1" width="{W-2}" height="{h-2}" rx="18" fill="none" stroke="{BORDER}" stroke-width="2"/>
</svg>
'''


# ---------------------------------------------------------------- header
def header():
    h = 340
    phrases = [
        "building native iOS apps with SwiftUI",
        "shipping fullstack apps with Angular & NestJS",
        "rendering real-time 3D on the web",
        "programming microcontrollers in C/C++",
        "wiring AI into interfaces",
    ]
    size, x0, y = 20, 92, 248
    cw = size * CW
    slot, T = 4.0, 4.0 * len(phrases)
    type_t, erase_t, hold_end = 0.055, 0.015, 3.2
    # every phrase must be fully erased inside its slot, or keyTimes exceed 1 and SMIL drops the animation
    assert all(hold_end + len(p) * erase_t < slot - 0.05 for p in phrases)

    def timeline(i):
        """(time, chars) points for phrase i over the full cycle."""
        n, o = len(phrases[i]), i * slot
        pts = [(0.0, 0)] if o > 0 else []
        pts += [(o + k * type_t, k) for k in range(n + 1)]
        pts += [(o + hold_end + k * erase_t, n - k) for k in range(n + 1)]
        return pts

    def anim(attr, pts, scale, base):
        kt = ";".join(f"{t / T:.4f}" for t, _ in pts)
        vals = ";".join(f"{base + c * scale:.1f}" for _, c in pts)
        return (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="{T}s" '
                f'calcMode="discrete" repeatCount="indefinite"/>')

    typed, cursor_pts = [], []
    for i, p in enumerate(phrases):
        pts = timeline(i)
        cursor_pts += [pt for pt in pts if pt[0] >= i * slot]
        typed.append(f'''
  <clipPath id="c{i}"><rect x="{x0}" y="{y-24}" width="0" height="34">{anim("width", pts, cw, 0)}</rect></clipPath>
  <g clip-path="url(#c{i})">{mono(x0, y, p, size, TEXT)}</g>''')
    cursor_pts.sort()
    if cursor_pts[0][0] > 0:
        cursor_pts.insert(0, (0.0, 0))
    cursor = (f'<rect class="blink" x="{x0}" y="{y-19}" width="11" height="24" rx="1.5" fill="#5eead4">'
              f'{anim("x", cursor_pts, cw, x0 + 2)}</rect>')

    # Two twisting ribbons of fine lines. Each is periodic in x and drawn one period wider
    # than the panel, so a plain CSS translate by one period loops seamlessly. The lines live
    # in a mask, so the static colour gradient stays put while the ribbons flow through it.
    def ribbon(period, cy, amp, width, lines, phi, x_from=330, x_to=1040):
        out = []
        step = period / 20
        start = x_from - period
        n = int((x_to - start) / step) + 2
        for j in range(lines):
            v = j / (lines - 1) - 0.5
            pts = []
            for i in range(n):
                x = start + i * step
                a = 2 * math.pi * x / period
                pts.append((x + v * width * 0.35 * math.sin(a + phi),
                            cy + amp * math.sin(a) + v * width * math.cos(a + phi)))
            d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
            for i in range(len(pts) - 1):  # Catmull-Rom -> cubic Bezier
                p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
                p3 = pts[min(i + 2, len(pts) - 1)]
                c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
                c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
                d += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
            op = 0.22 + 0.78 * (abs(2 * v) ** 2.2)  # bright edges, airy middle
            out.append(f'<path d="{d}" stroke-opacity="{op:.2f}"/>')
        return "".join(out)

    ribbons = f'''
  <mask id="rm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{h}">
    <g fill="none" stroke="#fff" stroke-width="1.1">
      <g class="breathe"><g class="ra">{ribbon(460, 175, 38, 120, 26, 0.9)}</g></g>
      <g class="rb" stroke-width=".8" opacity=".55">{ribbon(620, 165, 55, 80, 14, 2.4)}</g>
    </g>
  </mask>
  <rect width="{W}" height="{h}" fill="url(#rg)" mask="url(#rm)"/>'''

    defs = f'''
  <radialGradient id="o1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".38"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
  <radialGradient id="o2"><stop offset="0" stop-color="#0ea5e9" stop-opacity=".28"/><stop offset="1" stop-color="#0ea5e9" stop-opacity="0"/></radialGradient>
  <linearGradient id="rg" x1="590" x2="1000" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#22d3ee" stop-opacity="0"/><stop offset=".3" stop-color="#22d3ee"/>
    <stop offset=".65" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/></linearGradient>
  <linearGradient id="name" x1="0" x2="1"><stop offset="0" stop-color="#f0f6fc"/><stop offset="1" stop-color="#c4b5fd"/></linearGradient>
  <linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{BG}" stop-opacity="1"/><stop offset=".45" stop-color="{BG}" stop-opacity=".85"/><stop offset=".7" stop-color="{BG}" stop-opacity="0"/></linearGradient>'''
    style = '''
  .o1{animation:drift1 14s ease-in-out infinite alternate}
  .o2{animation:drift2 17s ease-in-out infinite alternate}
  .ra{animation:flowA 16s linear infinite}
  .rb{animation:flowB 30s linear infinite}
  .breathe{transform-origin:0 175px;animation:breathe 9s ease-in-out infinite alternate}
  .blink{animation:blink 1s steps(1) infinite}
  @keyframes drift1{to{transform:translate(160px,60px)}}
  @keyframes drift2{to{transform:translate(-180px,-40px)}}
  @keyframes flowA{to{transform:translateX(460px)}}
  @keyframes flowB{to{transform:translateX(620px)}}
  @keyframes breathe{from{transform:scaleY(.82)}to{transform:scaleY(1.12)}}
  @keyframes blink{50%{opacity:0}}'''
    body = f'''
  <circle class="o1" cx="760" cy="60" r="260" fill="url(#o1)"/>
  <circle class="o2" cx="920" cy="320" r="240" fill="url(#o2)"/>
  {ribbons}
  <rect width="{W}" height="{h}" fill="url(#fade)"/>
  {mono(60, 78, "~/maxipaas", 15, MUTED)}
  <text x="58" y="148" font-family="{SANS}" font-size="56" font-weight="700" fill="url(#name)" letter-spacing="-1.5">Hi, I'm Maximilian</text>
  <text x="60" y="188" font-family="{SANS}" font-size="21" fill="{MUTED}">Software developer <tspan fill="{DIM}">·</tspan> <tspan fill="{TEXT}">Media Informatics (M.Sc.)</tspan> at HSD Düsseldorf</text>
  {mono(60, y, "❯", size, "#5eead4")}
  {''.join(typed)}
  {cursor}
  {mono(60, 304, "fullstack · embedded · ios · real-time 3d · ai", 13, DIM)}'''
    return frame(h, body, defs, style)


# ---------------------------------------------------------------- stack
STACK = [
    ("languages", "#e6edf3", ["Swift", "TypeScript", "Python", "C", "C++", "C# / .NET", "JavaScript"]),
    ("web", "#60a5fa", ["Angular", "React", "Next.js", "Tailwind CSS", "HTML5 / CSS3", "Motion", "Vite", "PWA"]),
    ("ios", "#fb923c", ["SwiftUI", "SwiftData", "Swift Charts", "WidgetKit", "Live Activities", "MapKit"]),
    ("backend", "#4ade80", ["NestJS", "FastAPI", "Supabase", "PostgreSQL", "Firebase", "Zod"]),
    ("3d", "#a78bfa", ["three.js", "React Three Fiber", "WebGL", "GSAP", "Web Audio", "Blender"]),
    ("ai", "#2dd4bf", ["Claude API", "Whisper", "Transformers.js", "fal.ai", "Generative 3D"]),
    ("cloud", "#38bdf8", ["Azure", "Azure DevOps", "CI/CD Pipelines", "Docker", "Git", "IoT"]),
    ("embedded", "#facc15", ["STM32", "Microcontrollers", "Hardware-near C/C++"]),
    ("craft", "#f472b6", ["Scrum", "Domain-Driven Design", "Unit Testing", "Figma"]),
]


def stack():
    size, pad, ph, gap = 13, 13, 32, 10
    lx, px, right = 60, 180, W - 56
    y = 128
    rows, delay = [], 0
    for label, color, items in STACK:
        rows.append(mono(lx, y + 21, f"{label}/", 15, color))
        x = px
        for it in items:
            pw = len(it) * size * CW + 2 * pad
            if x + pw > right:
                x, y = px, y + ph + gap
            rows.append(f'''<g class="p" style="animation-delay:{delay:.2f}s">
    <rect x="{x}" y="{y}" width="{pw:.1f}" height="{ph}" rx="8" fill="{color}" fill-opacity=".09" stroke="{color}" stroke-opacity=".38"/>
    {mono(x + pad, y + 21, it, size, TEXT)}</g>''')
            x += pw + gap
            delay += 0.035
        y += ph + 22
    h = y + 36
    style = '''
  .p{animation:in .5s ease-out both}
  @keyframes in{from{opacity:0;transform:translateY(6px)}}'''
    body = f'''
  {mono(60, 70, "// what I work with", 15, MUTED)}
  <text x="60" y="100" font-family="{SANS}" font-size="15" fill="{DIM}">Technologies I have used at work, at university and in my own projects.</text>
  {''.join(rows)}'''
    return frame(h, body, style=style)


# ---------------------------------------------------------------- now
CARDS = [
    ("studying", "#fbbf24", ["Media Informatics (M.Sc.)", "Hochschule Düsseldorf"]),
    ("exploring", "#2dd4bf", ["AI-native interfaces:", "voice, LLMs, generative 3D"]),
    ("drawn to", "#a78bfa", ["real-time 3D, creative", "coding & installations"]),
]


def now():
    h = 230
    cw, gap, x0, y0, ch = 280, 20, 60, 96, 100
    cards = []
    for i, (k, color, lines) in enumerate(CARDS):
        x = x0 + i * (cw + gap)
        txt = "".join(f'<text x="{x+22}" y="{y0+64+j*24}" font-family="{SANS}" font-size="17" fill="{TEXT}">{escape(l)}</text>'
                      for j, l in enumerate(lines))
        cards.append(f'''<g class="c" style="animation-delay:{i*0.15:.2f}s">
    <rect x="{x}" y="{y0}" width="{cw}" height="{ch}" rx="12" fill="#0f141c" stroke="{BORDER}"/>
    <rect x="{x}" y="{y0+18}" width="3" height="{ch-36}" rx="1.5" fill="{color}"/>
    <circle cx="{x+26}" cy="{y0+30}" r="4" fill="{color}"><animate attributeName="opacity" values="1;.25;1" dur="2.4s" begin="{i*0.8}s" repeatCount="indefinite"/></circle>
    {mono(x+38, y0+35, k, 14, color)}
    {txt}</g>''')
    style = '''
  .c{animation:in .6s ease-out both}
  @keyframes in{from{opacity:0;transform:translateY(8px)}}'''
    body = f'''
  {mono(60, 62, "// right now", 15, MUTED)}
  {''.join(cards)}'''
    return frame(h, body, style=style)


(OUT / "header.svg").write_text(header())
(OUT / "stack.svg").write_text(stack())
(OUT / "now.svg").write_text(now())
print("ok")
