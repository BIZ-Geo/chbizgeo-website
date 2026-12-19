#!/usr/bin/env python3
"""Baut die Mehrregionen-Struktur: /de /fr /it + Root-Einstieg.

Phase 1 (Gerüst): DE trägt den aktuellen Inhalt; FR und IT sind Kopien mit
klar gekennzeichnetem Platzhalter-Banner (noch deutsche Inhalte). Pro Seite:
Sprach-Attribut, Sprach-Umschalter mit den richtigen Querverweisen, hreflang.

Ergebnis: Ordner _site/ mit index.html (Einstieg) und de/ fr/ it/. Die Inhalte
(Module, Kurse, Termine) kommen je Region aus _source/daten/<region>/*.csv; die
festen Seitentexte werden für FR/IT über translate_data.py übersetzt.
"""
import json, re, shutil, pathlib, subprocess, sys
from translate_data import TRIPLES

ROOT = pathlib.Path(__file__).resolve().parent.parent          # biz-geo-web

# DE -> {fr, it}: Übersetzungswörterbücher aus der Tabelle
DICT = {
    "fr": {de: fr for de, fr, it in TRIPLES},
    "it": {de: it for de, fr, it in TRIPLES},
}
# Vorkompilierte Ersetzer, längste Schlüssel zuerst (bündig, keine Teiltreffer)
def _compile(region):
    rules = []
    for de in sorted(DICT[region], key=len, reverse=True):
        core = r'\s+'.join(re.escape(p) for p in de.split())
        rules.append((re.compile(r'>(\s*)' + core + r'(\s*)<'),
                      re.compile(r'(alt|title|aria-label|content)="' + core + r'"'),
                      DICT[region][de]))
    return rules
_RULES = {r: _compile(r) for r in ("fr", "it")}


def translate(html, region):
    """Ersetzt deutsche Text-Knoten und Attributwerte durch die Übersetzung.
    Nur vollständige Knoten (>...<) bzw. Attributwerte werden getroffen –
    so kann 'Basismodul' nie in 'Basismodule' hineinragen."""
    for pat_text, pat_attr, val in _RULES[region]:
        # Leerraum am Rand des Knotens erhalten (sonst klebt z. B. «Tel.» am folgenden Link)
        html = pat_text.sub(lambda m, v=val: '>' + m.group(1) + v + m.group(2) + '<', html)
        html = pat_attr.sub(lambda m, v=val: m.group(1) + '="' + v + '"', html)
    return html
# Ausgabe nach _source/_site/ (von build.sh gesetzt; wird vor jedem Build geleert und von der
# GitHub Action als Pages-Artefakt veröffentlicht)
import os as _os
SITE = pathlib.Path(_os.environ.get("BIZGEO_SITE", ROOT / "_site"))
BASE = "https://biz-geo.github.io/chbizgeo-website"            # Livegang: -> https://biz-geo.ch

REGIONS = [("de", "Deutschschweiz", "Deutsch"),
           ("fr", "Romandie", "Français"),
           ("it", "Ticino", "Italiano")]
REGION_NAME = {c: n for c, n, _ in REGIONS}

# Regionale Sekretariate: ersetzen in Footer und auf der Kontaktseite das zentrale Sekretariat
# (Franziska André, Tschingel). Texte direkt in der Sprache der Region. Regionen ohne Eintrag
# zeigen das zentrale Sekretariat. «karte»: Eintrag der Karte «Regionale Ansprechpersonen», den das
# zentrale Sekretariat ersetzt (None = zentrales Sekretariat zuoberst einfügen).
SEKRETARIAT = {
    "fr": {"titel": "Secrétariat Romandie", "name": "Loane Berset", "strasse": None,
           "ort": "Hauterive NE", "mail": "loane.berset@biz-geo.ch", "tel": None,
           "tel_label": "Tél.", "zentral": "Secrétariat central", "eyebrow": "Secrétariat", "karte": "Romandie"},
    "it": {"titel": "Segreteria Ticino", "name": "Ladina Rauch", "strasse": "via Brunari 5",
           "ort": "6500 Bellinzona", "mail": "ladina.rauch@biz-geo.ch", "tel": None,
           "tel_label": "Tel.", "zentral": "Segreteria centrale", "eyebrow": "Segreteria", "karte": "Ticino"},
}
_ZENTRAL_MAIL = '<a href="mailto:franziska.andre@biz-geo.ch">franziska.andre@biz-geo.ch</a>'
_FOOTER_ALT = re.compile(r'Sekretariat<br>Franziska André<br>\s*Ringoldswilstrasse 228<br>3656 Tschingel<br>\s*'
                         r'Tel\. <a href="tel:\+41786741377">\+41 78 674 13 77</a><br>\s*' + re.escape(_ZENTRAL_MAIL))
_KONTAKT_ALT = re.compile(r'<p class="eyebrow">Sekretariat</p>(\s*<h2[^>]*>)Bildungszentrum Geomatik Schweiz</h2>\s*'
                          r'<p>\s*Franziska André<br>\s*Ringoldswilstrasse 228<br>\s*3656 Tschingel\s*</p>\s*'
                          r'<p>\s*Tel\. <a href="tel:\+41786741377">\+41 78 674 13 77</a><br>\s*'
                          r'E-Mail ' + re.escape(_ZENTRAL_MAIL) + r'\s*</p>')
_KONTAKT_H3 = '<h3>Regionale Ansprechpersonen</h3>'


def sekretariat(html, region, fname):
    """Setzt das regionale Sekretariat ein (vor der Übersetzung, auf dem deutschen Quelltext)."""
    s = SEKRETARIAT.get(region)
    if not s:
        return html
    mail = f'<a href="mailto:{s["mail"]}">{s["mail"]}</a>'
    tel = (f'{s["tel_label"]} <a href="tel:{s["tel"].replace(" ", "")}">{s["tel"]}</a><br>\n          '
           if s["tel"] else '')
    adresse = f'{s["strasse"]}<br>{s["ort"]}' if s["strasse"] else s["ort"]      # ohne Strasse: nur Ort
    html, n = _FOOTER_ALT.subn(f'{s["titel"]}<br>{s["name"]}<br>\n          {adresse}<br>\n'
                               f'          {tel}{mail}', html)
    assert n == 1, f"{region}/{fname}: Footer-Adresse nicht gefunden"
    if fname == "kontakt.html":
        tel_link = (f'{s["tel_label"]} <a href="tel:{s["tel"].replace(" ", "")}">{s["tel"]}</a><br>\n          '
                    if s["tel"] else '')
        html, n = _KONTAKT_ALT.subn(
            lambda m: f'<p class="eyebrow">{s["eyebrow"]}</p>{m.group(1)}{s["titel"]}</h2>\n        '
                      f'<p>\n          {s["name"]}<br>\n          {adresse}\n        </p>\n'
                      f'        <p>\n          {tel_link}E-mail {mail}\n        </p>', html)
        assert n == 1, f"{region}/kontakt.html: Sekretariat nicht gefunden"
        # Zentrales Sekretariat in der Karte «Regionale Ansprechpersonen»
        zentral = (f'<p><strong>{s["zentral"]}</strong><br>Franziska André<br>Ringoldswilstrasse 228, 3656 Tschingel<br>\n'
                   f'          {s["tel_label"]} <a href="tel:+41786741377">+41 78 674 13 77</a><br>\n          {_ZENTRAL_MAIL}</p>')
        if s["karte"]:
            html, n = re.subn(r'<p><strong>' + re.escape(s["karte"]) + r'</strong>.*?</p>', lambda m: zentral, html,
                              flags=re.S)
        else:
            html, n = html.replace(_KONTAKT_H3, _KONTAKT_H3 + '\n        ' + zentral, 1), html.count(_KONTAKT_H3)
        assert n == 1, f"{region}/kontakt.html: Karte nicht gefunden"
    return html


EXCLUDE = {"varianten.html", "design-vorschau.html",
           "biz-geo-komplett.html", "biz-geo-praesentation.html"}


def pages():
    return sorted(p.name for p in ROOT.glob("*.html") if p.name not in EXCLUDE)


def langs_block(region, fname):
    items = []
    for code, _, _ in REGIONS:
        cur = ' aria-current="true"' if code == region else ''
        items.append(f'<a href="../{code}/{fname}"{cur}>{code.upper()}</a>')
    return '<div class="langs">\n            ' + '\n            '.join(items) + '\n          </div>'


def hreflang(fname):
    out = [f'<link rel="alternate" hreflang="{c}" href="{BASE}/{c}/{fname}">' for c, _, _ in REGIONS]
    standard = f"{BASE}/" if fname == "index.html" else f"{BASE}/de/{fname}"
    out.append(f'<link rel="alternate" hreflang="x-default" href="{standard}">')
    return "\n".join(out)


# Kürzere Beschriftung nur im Hauptmenü, damit die Navigation in eine Zeile passt (Kopfzeile max. 1200 px).
# Überschriften, Breadcrumbs und Texte behalten die volle Bezeichnung.
NAV_KURZ = {"it": {">Attestato professionale federale</a>": ">Attestato professionale</a>"}}


def process(html, region, fname):
    # Inhalte übersetzen (nur FR/IT; DE bleibt Quelltext)
    html = sekretariat(html, region, fname)
    if region != "de":
        html = translate(html, region)
    if region in NAV_KURZ:
        def kuerzen(m):
            teil = m.group(0)
            for lang, kurz in NAV_KURZ[region].items():
                teil = teil.replace(lang, kurz)
            return teil
        html = re.sub(r'<nav class="nav".*?</nav>', kuerzen, html, count=1, flags=re.S)
    html = re.sub(r'<html lang="[^"]*"', f'<html lang="{region}"', html, count=1)
    # bestehende hreflang entfernen, korrekte setzen
    html = re.sub(r'\s*<link rel="alternate" hreflang="[^"]*"[^>]*>', '', html)
    html = re.sub(r'\s*<link rel="canonical"[^>]*>', '', html)
    html = html.replace('</head>', f'<link rel="canonical" href="{BASE}/{region}/{fname}">\n'
                        + hreflang(fname) + '\n</head>', 1)
    # Sprach-Umschalter mit echten Querverweisen
    html = re.sub(r'<div class="langs">.*?</div>', langs_block(region, fname), html, flags=re.S)
    html = html.replace('</head>', vorschau_tags(html, region, fname) + '\n</head>', 1)
    return html


def vorschau_tags(html, region, fname):
    """Angaben für die Link-Vorschau (LinkedIn, Teams, WhatsApp …) aus Titel und Beschreibung der Seite."""
    titel = re.search(r"<title>(.*?)</title>", html, re.S)
    beschr = re.search(r'<meta name="description" content="([^"]*)"', html)
    locale = {"de": "de_CH", "fr": "fr_CH", "it": "it_CH"}[region]
    tags = [("og:type", "website"), ("og:site_name", "BIZ Geo"), ("og:locale", locale),
            ("og:title", titel.group(1).strip() if titel else "BIZ Geo"),
            ("og:description", beschr.group(1) if beschr else ""),
            ("og:url", f"{BASE}/{region}/{fname}"), ("og:image", f"{BASE}/{region}/assets/vorschau.png"),
            ("og:image:width", "1200"), ("og:image:height", "630")]
    zeilen = [f'<meta property="{k}" content="{v}">' for k, v in tags if v]
    zeilen.append('<meta name="twitter:card" content="summary_large_image">')
    return "\n".join(zeilen)


def build_flat(region):
    """Erzeugt die Quellseiten in _source/ mit den Inhalten aus daten/<region>/."""
    env = {**_os.environ, "BIZGEO_REGION": region}
    for alt in ROOT.glob("modul-*.html"):      # Modulseiten der vorher gebauten Region entfernen
        alt.unlink()
    for s in ["build.py", "build_modules.py"]:
        subprocess.run([sys.executable, str(ROOT / "_build" / s)], check=True, cwd=str(ROOT), env=env)


STIL = """<style>
  :root{--navy:#16202B;--navy2:#2A3A4F;--greige:#DCD9D2;--font:"Segoe UI","Selawik",-apple-system,BlinkMacSystemFont,Roboto,Arial,sans-serif;}
  *{box-sizing:border-box;}
  body{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--navy);color:#fff;font-family:var(--font);padding:2rem;}
  .box{width:min(760px,100%);text-align:center;}
  .logo{width:76px;height:76px;margin:0 auto 1.5rem;display:block;}
  h1{font-size:clamp(1.5rem,3vw,2.2rem);margin:0 0 .4rem;letter-spacing:-.01em;}
  p.sub{color:var(--greige);opacity:.85;margin:0 0 2.25rem;}
  .regions{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;}
  @media(max-width:620px){.regions{grid-template-columns:1fr;}}
  .region{display:flex;flex-direction:column;gap:.35rem;padding:1.6rem 1.25rem;border-radius:6px;
    background:var(--navy2);color:#fff;text-decoration:none;transition:transform .16s ease,background .16s ease;position:relative;}
  .region:hover{transform:translateY(-4px);background:#33475f;}
  .region:focus-visible{outline:2px solid #fff;outline-offset:3px;}
  .region b{font-size:1.15rem;}
  .region span{font-size:.9rem;color:var(--greige);opacity:.85;}
  footer{margin-top:2.5rem;font-size:.8rem;color:var(--greige);opacity:.6;}
</style>"""

ROOT_INDEX = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BIZ Geo – Sprachregion wählen / Choisir la région / Scegli la regione</title>
<meta name="description" content="BIZ Geo – Bildungszentrum Geomatik Schweiz · Centre de formation géomatique Suisse · Centro di formazione geomatica Svizzera">
<link rel="canonical" href="__BASE__/">
<link rel="icon" type="image/png" sizes="256x256" href="de/assets/favicon.png">
<link rel="alternate" hreflang="de" href="__BASE__/de/index.html">
<link rel="alternate" hreflang="fr" href="__BASE__/fr/index.html">
<link rel="alternate" hreflang="it" href="__BASE__/it/index.html">
<link rel="alternate" hreflang="x-default" href="__BASE__/">
__STIL__
</head>
<body>
  <main class="box">
    <img class="logo" src="de/assets/logo-bizgeo.png" alt="BIZ Geo">
    <h1>Willkommen · Bienvenue · Benvenuti</h1>
    <p class="sub">Bitte wählen Sie Ihre Sprachregion. · Veuillez choisir votre région. · Scegli la tua regione.</p>
    <div class="regions">
      <a class="region" href="de/index.html" lang="de"><b>Deutschschweiz</b><span>Deutsch</span></a>
      <a class="region" href="fr/index.html" lang="fr"><b>Romandie</b><span>Français</span></a>
      <a class="region" href="it/index.html" lang="it"><b>Ticino</b><span>Italiano</span></a>
    </div>
    <footer>BIZ Geo – Bildungszentrum Geomatik Schweiz</footer>
  </main>
<script>
(function(){
  // Früheres Cookie der ersten Version entfernen
  document.cookie='bizgeo_region=; max-age=0; path=/';
  // Wiederkehrende Besucher direkt in die zuletzt besuchte Region (nur im Browser gespeichert, siehe site.js)
  var r=null; try{ r=localStorage.getItem('bizgeo_region'); }catch(e){}
  if(r==='de'||r==='fr'||r==='it'){ location.replace(r+'/index.html'); }
})();
</script>
</body>
</html>
""".replace("__BASE__", BASE).replace("__STIL__", STIL)

# Fehlerseite (GitHub Pages zeigt /404.html für jede unbekannte Adresse – deshalb absolute Links)
SEITE_404 = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Seite nicht gefunden – BIZ Geo</title>
<meta name="robots" content="noindex">
<link rel="icon" type="image/png" sizes="256x256" href="__BASE__/de/assets/favicon.png">
__STIL__
</head>
<body>
  <main class="box">
    <img class="logo" src="__BASE__/de/assets/logo-bizgeo.png" alt="BIZ Geo">
    <h1>Seite nicht gefunden · Page introuvable · Pagina non trovata</h1>
    <p class="sub">Diese Adresse gibt es nicht (mehr). · Cette adresse n’existe pas (ou plus). · Questo indirizzo non esiste (più).</p>
    <div class="regions">
      <a class="region" href="__BASE__/de/index.html" lang="de"><b>Deutschschweiz</b><span>Zur Startseite</span></a>
      <a class="region" href="__BASE__/fr/index.html" lang="fr"><b>Romandie</b><span>Vers l’accueil</span></a>
      <a class="region" href="__BASE__/it/index.html" lang="it"><b>Ticino</b><span>Alla pagina iniziale</span></a>
    </div>
    <footer>BIZ Geo – Bildungszentrum Geomatik Schweiz</footer>
  </main>
</body>
</html>
""".replace("__BASE__", BASE).replace("__STIL__", STIL)


def sprachwechsel_reparieren():
    """Die Regionen haben unterschiedliche Modulseiten (z. B. modul-s10 nur in /fr/, modul-o1 nur
    in /it/). Sprachumschalter und hreflang, die auf eine dort fehlende Seite zeigen, führen
    stattdessen zur Modulübersicht (fachausweis.html) der anderen Region bzw. entfallen."""
    vorhanden = {c: {p.name for p in (SITE / c).glob("*.html")} for c, _, _ in REGIONS}
    for region, _, _ in REGIONS:
        for seite in (SITE / region).glob("*.html"):
            html = seite.read_text(encoding="utf-8")
            neu = re.sub(r'href="\.\./(de|fr|it)/([\w.-]+\.html)"',
                         lambda m: m.group(0) if m.group(2) in vorhanden[m.group(1)]
                         else f'href="../{m.group(1)}/fachausweis.html"', html)
            neu = re.sub(r'\n?<link rel="alternate" hreflang="(de|fr|it|x-default)" href="[^"]*/(de|fr|it)/([\w.-]+\.html)">',
                         lambda m: m.group(0) if m.group(3) in vorhanden[m.group(2)] else "", neu)
            if neu != html:
                seite.write_text(neu, encoding="utf-8")


def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir()
    # Jede Region mit ihren eigenen Inhalten (daten/<region>/) bauen. DE zuletzt, damit die
    # Quellseiten in _source/ (index.html, fachausweis.html, …) deutsch und unverändert bleiben.
    for region in ("fr", "it", "de"):
        build_flat(region)
        plist = pages()
        rdir = SITE / region
        rdir.mkdir()
        shutil.copytree(ROOT / "assets", rdir / "assets")
        for fname in plist:
            html = (ROOT / fname).read_text(encoding="utf-8")
            (rdir / fname).write_text(process(html, region, fname), encoding="utf-8")
    (SITE / "index.html").write_text(ROOT_INDEX, encoding="utf-8")
    (SITE / "404.html").write_text(SEITE_404, encoding="utf-8")
    sprachwechsel_reparieren()
    for region, _, _ in REGIONS:
        sek = SEKRETARIAT.get(region) or {"name": "Franziska André", "tel": "+41 78 674 13 77",
                                         "mail": "franziska.andre@biz-geo.ch"}
        subprocess.run([sys.executable, str(ROOT / "_build" / "chatbot.py"), str(SITE / region),
                        json.dumps({k: sek.get(k) for k in ("name", "tel", "mail")}, ensure_ascii=False)],
                       check=True, cwd=str(ROOT / "_build"), env={**_os.environ, "BIZGEO_REGION": region})
    heute = __import__("datetime").date.today().isoformat()
    urls = [f"{BASE}/"] + [f"{BASE}/{r}/{p.name}" for r, _, _ in REGIONS for p in sorted((SITE / r).glob("*.html"))]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{heute}</lastmod></url>\n" for u in urls) + "</urlset>\n",
        encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print("Struktur gebaut in", SITE.name)
    print("  Root: index.html (Einstieg)")
    for region, _, _ in REGIONS:
        inhalt = subprocess.run([sys.executable, "-c", "import daten; print(daten.zusammenfassung())"],
                                cwd=str(ROOT / "_build"), env={**_os.environ, "BIZGEO_REGION": region},
                                capture_output=True, text=True, check=True).stdout.strip()
        anzahl = len(list((SITE / region).glob("*.html")))
        print(f"  /{region}/: {anzahl} Seiten + assets · {inhalt}")

    # Rest-Kontrolle: unübersetzte deutsche Text-Knoten in FR/IT?
    for region in ("fr", "it"):
        residual = set()
        for fname in sorted(p.name for p in (SITE / region).glob("*.html")):
            html = (SITE / region / fname).read_text(encoding="utf-8")
            for de in DICT[region]:
                core = r'\s+'.join(re.escape(p) for p in de.split())
                if re.search(r'>\s*' + core + r'\s*<', html):
                    residual.add(de)
        if residual:
            print(f"  ⚠ /{region}/: {len(residual)} deutsche Strings noch sichtbar:")
            for r in sorted(residual)[:20]:
                print("      -", r)
        else:
            print(f"  ✓ /{region}/: keine deutschen Text-Knoten mehr gefunden")


if __name__ == "__main__":
    main()
