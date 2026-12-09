"""Erzeugt das App-Symbol des Energie-Dashboards (Haus mit Blitz) in allen Größen und
schreibt icon.ico (Symbol der exe) sowie energie/icons.py neu.
Nur für Entwickler, braucht Pillow:

    pip install pillow
    python tools/symbol_erzeugen.py

Die Symbole der Bereiche (solar/icons.py, wp/icons.py) bleiben unverändert.
"""
import base64
import math
import os

from PIL import Image, ImageDraw

S = 1024
AMBER = (245, 165, 36, 255)
TEAL = (45, 212, 191, 255)
BG = (11, 14, 17, 255)
PANEL = (21, 27, 33, 255)


def draw(rounded=False):
    im = Image.new("RGBA", (S, S), BG if not rounded else (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if rounded:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=200, fill=BG)
    w = int(S * 0.045)
    # Sonne oben rechts
    cx, cy, r = S * 0.76, S * 0.22, S * 0.075
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=AMBER)
    for i in range(8):
        a = math.radians(i * 45)
        x1, y1 = cx + math.cos(a) * r * 1.45, cy + math.sin(a) * r * 1.45
        x2, y2 = cx + math.cos(a) * r * 2.0, cy + math.sin(a) * r * 2.0
        d.line([x1, y1, x2, y2], fill=AMBER, width=int(S * 0.022))
    # Haus
    dach = [(S * 0.14, S * 0.50), (S * 0.47, S * 0.20), (S * 0.80, S * 0.50)]
    korpus = [S * 0.22, S * 0.47, S * 0.72, S * 0.86]
    d.rectangle(korpus, fill=PANEL)
    d.polygon([(S * 0.18, S * 0.49), (S * 0.47, S * 0.23), (S * 0.76, S * 0.49)], fill=PANEL)
    d.line(dach, fill=TEAL, width=w, joint="curve")
    for p in (dach[0], dach[2]):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=TEAL)
    d.line([(korpus[0], S * 0.47), (korpus[0], korpus[3]), (korpus[2], korpus[3]), (korpus[2], S * 0.47)],
           fill=TEAL, width=w, joint="curve")
    # Blitz
    blitz = [(S * 0.52, S * 0.40), (S * 0.36, S * 0.64), (S * 0.47, S * 0.64), (S * 0.41, S * 0.82),
             (S * 0.60, S * 0.56), (S * 0.49, S * 0.56)]
    d.polygon(blitz, fill=AMBER)
    return im


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = "tools/_symbol"
    os.makedirs(out, exist_ok=True)
    full = draw(False)
    for n in (180, 152, 167, 192, 512):
        full.resize((n, n), Image.LANCZOS).convert("RGB").save(f"{out}/icon-{n}.png", optimize=True)
    rnd = draw(True)
    rnd.save("icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    rnd.resize((64, 64), Image.LANCZOS).save(f"{out}/favicon-64.png", optimize=True)
    full.resize((512, 512), Image.LANCZOS).convert("RGB").save("docs/app-symbol.png", optimize=True)
    files = {"apple-touch-icon.png": "icon-180.png", "icon-152.png": "icon-152.png", "icon-167.png": "icon-167.png",
             "icon-180.png": "icon-180.png", "icon-192.png": "icon-192.png", "icon-512.png": "icon-512.png",
             "favicon.png": "favicon-64.png"}
    lines = ['"""App-Symbole (PNG), fest eingebaut – keine Zusatzdateien neben der exe nötig.',
             'Erzeugt mit tools/symbol_erzeugen.py (Pillow). Nicht von Hand bearbeiten."""', '', 'import base64', '',
             '_B64 = {']
    for name, src in files.items():
        with open(f"{out}/{src}", "rb") as f:
            b = base64.b64encode(f.read()).decode()
        lines.append(f'    "{name}": (')
        lines += [f'        "{b[i:i + 100]}"' for i in range(0, len(b), 100)]
        lines.append('    ),')
    lines += ['}', '', 'ICONS = {"/" + k: base64.b64decode(v) for k, v in _B64.items()}',
              'ICONS["/apple-touch-icon-precomposed.png"] = ICONS["/apple-touch-icon.png"]', '']
    with open("energie/icons.py", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("icon.ico, docs/app-symbol.png und energie/icons.py erneuert")
