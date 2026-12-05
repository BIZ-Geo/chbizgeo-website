#!/usr/bin/env python3
"""Erzeugt das Hero-Bild der Startseite: Geländeprofile mit Fixpunkten (assets/hero-gelaende.svg).

Statt eines Fotos eine Grafik aus dem Fach selbst: ein alpines Geländemodell, als
hintereinander gestaffelte Querprofile in Perspektive gezeichnet (wie ein Profilschnitt
durch ein Höhenmodell), darüber drei Fixpunkte mit LV95-Koordinaten und gestrichelten
Visurlinien. Hintere Profile werden von vorderen verdeckt (Füllung in Deep Geo Navy).

CD-konform: Linien weiss mit nach hinten abnehmender Deckung, Fixpunkte und Beschriftung in
Greige – kein Logo-Rot. Einmal ausführen und das SVG committen (braucht numpy):
    python3 _source/_build/hero_gelaende.py
"""
import math, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1200, 640
NAVY, GREIGE = "#16202B", "#DCD9D2"
PROFILE = 54                      # Anzahl Querprofile (hinten -> vorne)
SCHRITT = 8                       # Abstand der Stützpunkte in px


def gelaende(u, v):
    """Höhe 0..~1 an der Stelle u (quer, 0..1) und v (Tiefe, 0..1): Alpenkamm mit Tälern."""
    h = np.zeros_like(u)
    gipfel = [(0.62, 0.30, 1.00, 0.10, 0.18), (0.80, 0.42, 0.85, 0.08, 0.14), (0.45, 0.55, 0.70, 0.09, 0.16),
              (0.95, 0.20, 0.75, 0.10, 0.20), (0.30, 0.25, 0.55, 0.12, 0.20), (0.70, 0.70, 0.45, 0.14, 0.12)]
    for cx, cv, amp, su, sv in gipfel:
        h += amp * np.exp(-(((u - cx) ** 2) / (2 * su ** 2) + ((v - cv) ** 2) / (2 * sv ** 2)))
    # Grate und Rinnen: gefaltete Sinuswellen (gibt dem Relief Struktur, ohne Rauschen)
    h += 0.10 * np.abs(np.sin(u * 23 + v * 7)) * np.exp(-((v - 0.4) ** 2) / 0.08)
    h += 0.06 * np.sin(u * 41 + v * 17) * h
    h += 0.05 * np.sin(u * 9 - v * 5)
    return np.clip(h, 0, None)


def profile():
    """Liste der Profile von hinten nach vorne: (Punkte, Deckung, Strichstärke)."""
    out = []
    xs = np.arange(-40, W + 41, SCHRITT, dtype=float)
    for k in range(PROFILE):
        t = k / (PROFILE - 1)                  # 0 hinten, 1 vorne
        basis = 150 + (t ** 1.35) * (H - 120)   # Perspektive: vorne grössere Abstände
        hoehe = 120 + 230 * t                   # vorne höhere Ausschläge
        u = (xs / W - 0.5) * (0.75 + 0.35 * t) + 0.5   # vorne breiterer Ausschnitt
        v = np.full_like(u, 1 - t)
        ys = basis - gelaende(u, v) * hoehe
        out.append((list(zip(xs, ys)), 0.16 + 0.64 * t ** 1.1, 0.9 + 0.7 * t, basis))
    return out


def pfad(punkte):
    p = [f"{punkte[0][0]:.0f},{punkte[0][1]:.0f}"] + [f"{x:.0f},{y:.0f}" for x, y in punkte[1:]]
    return "M" + " L".join(p)


def main():
    teile = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice">']
    prof = profile()
    for punkte, deckung, breite, _ in prof:
        unten = f" L{punkte[-1][0]:.0f},{H + 10} L{punkte[0][0]:.0f},{H + 10} Z"
        teile.append(f'<path d="{pfad(punkte)}{unten}" fill="{NAVY}" stroke="#fff" '
                     f'stroke-opacity="{deckung:.2f}" stroke-width="{breite:.2f}" stroke-linejoin="round"/>')
    # Fixpunkte auf drei vorderen Profilen, mit Visurlinien und LV95-Koordinaten
    fix = []
    for k, x, name, e, n, hm in ((33, 820, "FP 214", "2'683'240", "1'247'110", "1'412.6"),
                                 (40, 990, "FP 215", "2'684'105", "1'246'480", "1'198.3"),
                                 (47, 1110, "FP 216", "2'684'870", "1'245'930", "986.1")):
        punkte = prof[k][0]
        y = min(punkte, key=lambda p: abs(p[0] - x))[1]
        fix.append((x, y, name, e, n, hm))
    for (x1, y1, *_), (x2, y2, *_) in zip(fix, fix[1:]):
        teile.append(f'<line x1="{x1}" y1="{y1:.0f}" x2="{x2}" y2="{y2:.0f}" stroke="{GREIGE}" '
                     f'stroke-opacity=".55" stroke-width="1" stroke-dasharray="4 5"/>')
    for x, y, name, e, n, hm in fix:
        rechts = x > W - 260                  # Beschriftung am rechten Rand nach links setzen
        tx, anker = (x - 14, "end") if rechts else (x + 14, "start")
        teile.append(f'<path d="M{x},{y - 9:.0f} l8,13 h-16 Z" fill="{NAVY}" stroke="{GREIGE}" stroke-width="1.4"/>')
        teile.append(f'<circle cx="{x}" cy="{y - 4:.0f}" r="1.6" fill="{GREIGE}"/>')
        teile.append(f'<text x="{tx}" y="{y - 14:.0f}" text-anchor="{anker}" fill="{GREIGE}" fill-opacity=".85" '
                     f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11" '
                     f'letter-spacing=".04em">{name}</text>')
        teile.append(f'<text x="{tx}" y="{y:.0f}" text-anchor="{anker}" fill="{GREIGE}" fill-opacity=".6" '
                     f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="10">'
                     f'E {e} · N {n} · H {hm}</text>')
    teile.append("</svg>")
    ziel = ROOT / "assets" / "hero-gelaende.svg"
    ziel.write_text("\n".join(teile) + "\n", encoding="utf-8")
    print(ziel.name, f"{ziel.stat().st_size / 1024:.0f} KB")
    vorschaubild()


def vorschaubild():
    """Bild für die Link-Vorschau (Open Graph, 1200×630): Logo, «BIZ Geo», dieselben Geländeprofile.
    Sprachneutral, damit es für DE/FR/IT passt. Braucht Pillow und eine Systemschrift (nur lokal)."""
    from PIL import Image, ImageDraw, ImageFont
    B, Hh = 1200, 630
    bild = Image.new("RGB", (B, Hh), NAVY)
    ebene = Image.new("RGBA", (B, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ebene)
    dx, sy = 380, 0.78                          # Profile nach rechts unten versetzen und stauchen
    for punkte, deckung, breite, _ in profile():
        pts = [(x * 0.72 + dx, 120 + y * sy) for x, y in punkte]
        d.polygon(pts + [(pts[-1][0], Hh), (pts[0][0], Hh)], fill=(22, 32, 43, 255))
        d.line(pts, fill=(255, 255, 255, int(255 * deckung)), width=max(1, round(breite)))
    verlauf = Image.linear_gradient("L").rotate(90).resize((B, Hh))   # links transparent, rechts deckend
    maske = verlauf.point(lambda v: 0 if v < 70 else min(255, (v - 70) * 3))
    bild.paste(ebene, (0, 0), Image.composite(ebene, Image.new("RGBA", (B, Hh)), maske))
    logo = Image.open(ROOT / "assets" / "logo-bizgeo.png").convert("RGBA").resize((150, 150))
    bild.paste(logo, (90, 120), logo)
    schrift = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    ImageDraw.Draw(bild).text((90, 320), "BIZ Geo", font=ImageFont.truetype(schrift, 96), fill="#FFFFFF")
    ImageDraw.Draw(bild).text((94, 440), "Geomatik · Géomatique · Geomatica", font=ImageFont.truetype(schrift, 32),
                              fill=GREIGE)
    ziel = ROOT / "assets" / "vorschau.png"
    bild.save(ziel, optimize=True)
    print(ziel.name, f"{ziel.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
