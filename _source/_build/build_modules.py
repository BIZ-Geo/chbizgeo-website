#!/usr/bin/env python3
"""Erzeugt eine Detailseite pro Modul: modul-<key>.html

Vorlage + Daten getrennt: die Moduldaten (Beschreibung, Kompetenzen,
Voraussetzungen, Kurse, Lektionen, Kosten) stehen je Sprachregion in
_source/daten/<region>/module.csv.
"""
import html as _html, pathlib
import daten
from daten import t

ROOT = pathlib.Path(__file__).resolve().parent.parent
index = (ROOT / "index.html").read_text(encoding="utf-8")

HEADER = index[index.index("<!-- ================================================================ HEADER -->"):
               index.index("<!-- ================================================================== HERO -->")]
FOOTER = index[index.index("<!-- ================================================================ FOOTER -->"):
               index.index('<script src="assets/site.js"></script>')]

HEAD = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} – BIZ Geo</title>
<meta name="description" content="{desc}">
<link rel="icon" type="image/png" sizes="256x256" href="assets/favicon.png">
<link rel="apple-touch-icon" href="assets/favicon.png">
<link rel="stylesheet" href="assets/styles.css">
<link rel="stylesheet" href="assets/chatbot.css">
</head>
<body>
"""
TAIL = ('<script src="assets/site.js"></script>\n'
        '<script src="assets/chatbot.js"></script>\n</body>\n</html>\n')


def esc(s):
    return _html.escape(s, quote=False)


def outcomes_html(items):
    if not items:
        return ""
    if len(items) == 1:
        return f'<p class="lead">{esc(items[0])}</p>'
    lis = "".join(f"<li>{esc(x)}</li>" for x in items)
    return f'<ul class="ul-check">{lis}</ul>'


def facts_html(m):
    facts = []
    if m.get("lektionen"):
        facts.append(("Unterrichtszeit", m["lektionen"]))
    if m.get("kosten"):
        facts.append(("Modulkosten", m["kosten"]))
    facts.append(("Kategorie", "Basismodul" if m["kind"] == "basis" else "Wahlmodul"))
    cells = "".join(
        f'<div class="mfact"><span class="mfact__label">{esc(l)}</span>'
        f'<b class="mfact__value">{esc(v)}</b></div>' for l, v in facts)
    return f'<div class="mfacts">{cells}</div>'


def block(title, inner):
    if not inner:
        return ""
    return (f'<section class="section section--tight">\n  <div class="wrap">\n'
            f'    <h2 class="eyebrow">{esc(title)}</h2>\n{inner}\n  </div>\n</section>\n')


def voraussetzungen_html(m):
    v = m.get("voraussetzungen")
    if not v:
        return ""
    if isinstance(v, str):
        return f'<p class="lead">{esc(v)}</p>'
    if len(v) == 1:
        return f'<p class="lead">{esc(v[0])}</p>'
    return '<ul class="ul-check">' + "".join(f"<li>{esc(x)}</li>" for x in v) + "</ul>"


def kurse_html(m):
    k = m.get("kurse")
    if not k:
        return ""
    chips = "".join(f'<span class="chip">{esc(x)}</span>' for x in k)
    return f'<div class="chips">{chips}</div>'


def absatz_html(text):
    """Mehrzeiliger Text aus dem Excel: Zeilen mit «- » werden Aufzählungen, der Rest Absätze."""
    out, liste = [], []
    for z in [z.strip() for z in text.splitlines() if z.strip()]:
        if z.startswith(("- ", "• ", "– ")):
            liste.append(f"<li>{esc(z[2:].strip())}</li>")
            continue
        if liste:
            out.append(f'<ul>{"".join(liste)}</ul>'); liste = []
        out.append(f"<p>{esc(z)}</p>")
    if liste:
        out.append(f'<ul>{"".join(liste)}</ul>')
    return "".join(out)


def kurse_details_html(m):
    """Enthaltene Kurse: aufklappbar mit den Details aus kurse.csv; Kurse ohne Details als einfache Zeile."""
    kurse = m.get("kurse") or []
    if not kurse:
        return ""
    details = KURSDETAILS
    out = []
    for name in kurse:
        d = details.get((m["code"], name), {})
        fakten = " · ".join(x for x in ((f"{d['lektionen']} {t('lektionen')}" if d.get("lektionen") else ""),
                                         d.get("kosten", "")) if x)
        kopf = (f'<span class="kurs__name">{esc(name)}</span>'
                + (f'<span class="kurs__fakten">{esc(fakten)}</span>' if fakten else ""))
        inhalt = "".join(f'<h3>{esc(t("k_" + feld))}</h3>{absatz_html(d[feld])}'
                         for feld in ("beschreibung", "voraussetzungen", "ziel", "inhalt") if d.get(feld))
        if inhalt:
            out.append(f'<details class="kurs"><summary>{kopf}</summary><div class="kurs__inhalt">{inhalt}</div></details>')
        else:
            out.append(f'<div class="kurs kurs--kurz">{kopf}</div>')
    return f'<div class="kurse">{"".join(out)}</div>'


def termine_html(m):
    """Nächste Termine des Moduls aus dem Kalender (Spalte «Modul» im Blatt «Termine»)."""
    events = [e for e in EVENTS if e["modul"] == m["code"]]
    if not events:
        return ""
    zeilen = []
    for _, serien in daten.termin_serien(events):
        for e in serien:
            zeilen.append(f'<li><b>{esc(e["datum_lang"])}</b><span><span class="termine__titel">{esc(e["titel"])}</span>'
                          f'<br>{esc(e["meta"])}</span></li>')
    return (f'<ul class="termine">{"".join(zeilen[:6])}</ul>'
            f'<p class="mt-2"><a class="card__link" href="veranstaltungen.html">{esc(t("alle_termine"))}</a></p>')


def page(key, m):
    code = m["code"]
    kind = m["kind"]
    ey = m["bild"]                           # B*.png greige, S*.png navy (Originalfarbe)
    cat = "Basismodul" if kind == "basis" else "Wahlmodul"
    lead = m.get("lead", "")
    bp = "btn--solid" if kind == "basis" else "btn--primary"
    bs = "btn--outline" if kind == "basis" else "btn--ghost"
    body = f"""
<section class="section modul-banner modul-banner--{kind}">
  <div class="wrap">
    <p class="breadcrumb"><a href="index.html">Start</a> &nbsp;/&nbsp;
      <a href="fachausweis.html">Eidg. Fachausweis</a> &nbsp;/&nbsp; {t('modul')} {code}</p>
    <div class="modul-banner__inner">
      <div>
        <p class="eyebrow">{cat}</p>
        <h1>{t('modul')} {code} – {esc(m['title'])}</h1>
        {f'<p class="lead">{esc(lead)}</p>' if lead else ''}
        <div class="hero__actions">
          <a class="btn {bp}" href="anmeldung.html">Kursdaten &amp; Anmeldung</a>
          <a class="btn {bs}" href="fachausweis.html">Zur Übersicht</a>
        </div>
      </div>
      <div class="modul-banner__art">
        <img src="assets/eyecatcher/{ey}.png" alt="{t('eyecatcher_modul')} {code} – {esc(m['title'])}">
      </div>
    </div>
  </div>
</section>

<section class="section section--tight">
  <div class="wrap">{facts_html(m)}</div>
</section>
"""
    body += block("Ihre Kompetenzen nach der Modulprüfung", outcomes_html(m.get("outcomes", [])))
    body += block("Voraussetzungen", voraussetzungen_html(m))
    body += block(t("naechste_termine"), termine_html(m))
    body += block("Enthaltene Kurse und Lernziele", kurse_details_html(m))
    body += """
<section class="section section--tight">
  <div class="wrap">
    <div class="cta">
      <div><h2>{bereit}</h2>
      <p style="margin:.4rem 0 0;opacity:.85">Nächste Kursdaten und Online-Anmeldung im Anmeldebereich.</p></div>
      <a class="btn btn--primary" href="anmeldung.html">Zur Anmeldung</a>
    </div>
  </div>
</section>
""".replace("{bereit}", esc(t("bereit").format(code=code))).replace("{code}", code)

    im = t("basismodul_im") if kind == "basis" else t("wahlmodul_im")
    doc = (HEAD.format(title=esc(f"{t('modul')} {code} – {m['title']}"),
                       desc=esc(f"{t('modul')} {code} {m['title']} – {im}"))
           + HEADER + '<main id="inhalt">\n' + body + "</main>\n\n" + FOOTER + TAIL)
    (ROOT / f"modul-{key}.html").write_text(doc, encoding="utf-8")
    return f"modul-{key}.html"


# ------------------------------------------------------------------ Moduldaten
# Quelle: _source/daten/<region>/module.csv (Region über BIZGEO_REGION)
MODULES = daten.module()
EVENTS = daten.veranstaltungen()
KURSDETAILS = daten.kursdetails()

if __name__ == "__main__":
    for key, m in MODULES.items():
        print("geschrieben:", page(key, m))
    print(f"\n{len(MODULES)} Modulseiten erzeugt.")
