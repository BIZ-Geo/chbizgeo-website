#!/usr/bin/env python3
"""Erzeugt das Hero-Bild der Startseite (assets/hero-gelaende.svg) und das Vorschaubild für
geteilte Links (assets/vorschau.png): eine ruhige Höhenlinienkarte.

Statt eines Fotos eine Grafik aus dem Fach: ein einzelnes Bergmassiv von oben, wie auf der
Landeskarte – wenige, feine Höhenlinien mit weitem Abstand und ein kleines Gipfeldreieck,
ohne Beschriftung. Die Höhenlinien selbst rechnet contours.py (Geländemodell + Marching Squares);
dieses Skript nutzt dessen Funktionen.

CD-konform: Linien weiss mit geringer Deckung auf Deep Geo Navy, Gipfelpunkt in Greige – kein
Logo-Rot. Einmal lokal ausführen und die Dateien committen (braucht numpy und Pillow):
    python3 _source/_build/hero_gelaende.py
"""
import pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAVY, GREIGE = "#16202B", "#DCD9D2"

# Funktionen aus contours.py übernehmen, ohne dessen Dateien neu zu schreiben (Rest des Skripts)
_quelle = (ROOT / "_build" / "contours.py").read_text(encoding="utf-8")
_ns = {"__file__": str(ROOT / "_build" / "contours.py")}
exec(compile(_quelle.split("# Zwei unterschiedliche Gelände")[0], "contours.py", "exec"), _ns)
W, H = _ns["W"], _ns["H"]                                   # 1200 × 820

GIPFEL = [(W * 0.70, H * 0.45, 1.0, 230, 200),               # Hauptmassiv rechts der Mitte
          (W * 0.92, H * 0.75, 0.45, 180, 160),
          (W * 0.50, H * 0.85, 0.30, 200, 150)]
STUFEN = 11                                                  # wenige Höhenlinien = ruhiges Bild


def hoehenlinien():
    """[(Punkte, Deckung, Strichstärke)] und die Lage des Gipfels."""
    xs, ys, F = _ns["terrain"](12, GIPFEL)
    lo, hi = float(F.min()), float(F.max())
    linien = []
    for i, stufe in enumerate(np.linspace(lo + (hi - lo) * 0.12, hi - (hi - lo) * 0.06, STUFEN)):
        for poly in _ns["stitch"](_ns["iso_segments"](xs, ys, F, stufe)):
            pts = _ns["simplify"](_ns["chaikin"](poly, 3), step=4.0)
            if len(pts) > 6:
                linien.append((pts, 0.10 + 0.02 * i, 1.4 if i % 5 == 0 else 0.9))
    j, i = np.unravel_index(np.argmax(F), F.shape)
    return linien, (float(xs[i]), float(ys[j]))


def main():
    linien, (gx, gy) = hoehenlinien()
    teile = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMaxYMid slice">']
    for pts, deckung, breite in linien:
        teile.append(f'<path d="{_ns["to_path"](pts)}" fill="none" stroke="#fff" stroke-opacity="{deckung:.2f}" '
                     f'stroke-width="{breite}" stroke-linejoin="round"/>')
    teile.append(f'<path d="M{gx:.0f},{gy - 8:.0f} l7,12 h-14 Z" fill="none" stroke="{GREIGE}" '
                 f'stroke-opacity=".7" stroke-width="1.3"/>')
    teile.append("</svg>")
    ziel = ROOT / "assets" / "hero-gelaende.svg"
    ziel.write_text("\n".join(teile) + "\n", encoding="utf-8")
    print(ziel.name, f"{ziel.stat().st_size / 1024:.0f} KB")
    vorschaubild(linien, (gx, gy))


def vorschaubild(linien, gipfel):
    """Bild für die Link-Vorschau (Open Graph, 1200×630): Logo, «BIZ Geo», dieselbe Höhenlinienkarte.
    Sprachneutral, damit es für DE/FR/IT passt. Braucht Pillow und eine Systemschrift (nur lokal)."""
    from PIL import Image, ImageDraw, ImageFont
    B, Hh = 1200, 630
    bild = Image.new("RGB", (B, Hh), NAVY)
    ebene = Image.new("RGBA", (B, Hh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ebene)
    dx, dy, s = 330, -40, 0.85                   # Karte nach rechts versetzen und leicht verkleinern
    for pts, deckung, breite in linien:
        d.line([(x * s + dx, y * s + dy) for x, y in pts], fill=(255, 255, 255, int(255 * (deckung + .08))),
               width=max(1, round(breite * 1.3)))
    gx, gy = gipfel[0] * s + dx, gipfel[1] * s + dy
    d.polygon([(gx, gy - 9), (gx + 8, gy + 5), (gx - 8, gy + 5)], outline=(220, 217, 210, 200))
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
