#!/usr/bin/env python3
"""Baut die Unterseiten des BIZ-Geo-Prototyps mit gemeinsamem Header/Footer.

Header und Footer werden aus index.html extrahiert, damit es genau eine
Quelle der Wahrheit gibt. Aufruf:  python3 _build/build.py
"""
import datetime, html, re, pathlib
import daten

esc = lambda t: html.escape(t, quote=False)
MODULE = daten.module()
EVENTS = daten.veranstaltungen()
HIGHLIGHTS = daten.highlights(EVENTS)
# «Aktuelle Kurse» (Weiterbildung): nächste Einzel- und Modulkurse, jeder Kurs nur einmal
KURSE = list({e["titel"]: e for e in reversed([e for e in EVENTS if e["typ"] in ("Kurs", "Unterricht")])}.values())
KURSE = sorted(KURSE, key=lambda e: (e["von"], e["titel"]))[:3]


def kursbild(e):
    """Eyecatcher eines Termins: Bild des zugehörigen Moduls, sonst das 3D-Motiv."""
    return MODULE.get(e["modul"].lower(), {}).get("bild") or "S2"


def kursart(e):
    """Kachelfarbe eines Termins: wie das Modul (Basis greige, Wahl navy); ohne Modul wie das 3D-Motiv."""
    return MODULE.get(e["modul"].lower(), {}).get("kind") or "wahl"

ROOT = pathlib.Path(__file__).resolve().parent.parent
index = (ROOT / "index.html").read_text(encoding="utf-8")


def home_module(kind):
    return "".join(f"""      <a class="module module--{kind}" href="modul-{k}.html">
        <img class="module__icon" src="assets/eyecatcher/{m['bild']}.png" alt="{daten.t('eyecatcher_modul')} {m['code']} – {esc(m['title'])}" loading="lazy">
        <span class="module__body">
          <span class="module__code">{daten.t('modul')} {m['code']}</span>
          <span class="module__title">{esc(m['title'])}</span>
        </span>
      </a>
""" for k, m in MODULE.items() if m["kind"] == kind)


def home_termine():
    mon = daten.MONATE_KURZ[daten.REGION]
    # markierte Termine (startseite=ja) zuerst; fehlen welche, mit den nächsten Terminen auffüllen
    serien = [z for _, zeilen in daten.termin_serien(EVENTS) for z in zeilen]
    termine = [e for e in serien if e["startseite"]][:5]
    termine += [e for e in serien if not e["startseite"]][:5 - len(termine)]
    termine.sort(key=lambda e: (e["von"], e["titel"]))
    if not termine:
        return f'      <li class="events__leer">{esc(daten.t("keine_termine"))}</li>\n'
    return "".join(f"""      <li>
        <span class="event__date"><b>{e["von"].day:02}</b><span>{mon[e["von"].month - 1]}</span></span>
        <span>
          <span class="event__title">{esc(e["titel"])}</span><br>
          <span class="event__meta">{esc(e["meta"])}</span>
        </span>
        <span class="event__tag">{e["typ"]}</span>
      </li>
""" for e in termine)


def home_highlights():
    out = ""
    # Highlights mit startseite=ja zuerst, dann nach Datum; höchstens drei Kacheln
    for h in sorted(HIGHLIGHTS, key=lambda h: not h["startseite"])[:3]:
        zeilen = [h["ort"], h["wann"]] if h["mehrfach"] else [h["wann"]]
        zeilen.append(h["text"])
        tag = (f'        <span class="event__tag card__tag">{daten.t("partner")} · {esc(h["partner"])}</span>\n'
               if h["partner"] else "")
        out += ('      <a class="card card--tone" href="veranstaltungen.html#highlights">\n'
                f'        <h3>{esc(h["titel"])}</h3>\n'
                + "".join(f"        <p>{esc(z)}</p>\n" for z in zeilen if z)
                + tag + "      </a>\n")
    return out or f'      <p class="grid__leer">{esc(daten.t("keine_highlights"))}</p>\n'


def nav_module():
    """Untermenü «Eidg. Fachausweis»: Basis-/Wahlmodule mit dem Code-Bereich der Region (z. B. S1–S10)."""
    def bereich(kind):
        codes = [m["code"] for m in MODULE.values() if m["kind"] == kind]
        return f"{codes[0]}–{codes[-1]}" if codes else ""
    return (f'            <li><a href="fachausweis.html#basismodule">{daten.t("basismodule")} {bereich("basis")}</a></li>\n'
            f'            <li><a href="fachausweis.html#wahlmodule">{daten.t("wahlmodule")} {bereich("wahl")}</a></li>\n')


def home_zahlen():
    n_fg = len(daten.fachgebiete())
    return (f'      <div class="fact"><b>{len(MODULE)}</b><span>Module im Lehrgang</span></div>\n'
            '      <div class="fact"><b>3</b><span>Sprachregionen</span></div>\n'
            f'      <div class="fact"><b>{n_fg}</b><span>Fachgebiete im Kursangebot</span></div>\n'
            '      <div class="fact"><b>1</b><span>eidg. Fachausweis</span></div>\n')


_n_basis = sum(1 for m in MODULE.values() if m["kind"] == "basis")
# Datengetriebene Bereiche der Startseite (zwischen <!-- DATEN:x --> und <!-- /DATEN:x -->) füllen
for _name, _inhalt in (("basismodule", home_module("basis")), ("wahlmodule", home_module("wahl")),
                       ("termine", home_termine()), ("highlights", home_highlights()),
                       ("modulzahl", "    <h2>" + esc(daten.satz("modulzahl", b=_n_basis, w=len(MODULE) - _n_basis)) + "</h2>\n"),
                       ("zahlen", home_zahlen()), ("nav-module", nav_module())):
    index = re.sub(rf"(<!-- DATEN:{_name} -->\n).*?(<!-- /DATEN:{_name} -->)",
                   lambda mt, i=_inhalt: mt.group(1) + i + mt.group(2), index, flags=re.S)
index = re.sub(r"© \d{4} BIZ Geo", f"© {datetime.date.today().year} BIZ Geo", index)
(ROOT / "index.html").write_text(index, encoding="utf-8")

HEADER = index[index.index("<!-- ================================================================ HEADER -->"):
               index.index("<!-- ================================================================== HERO -->")]
FOOTER = index[index.index("<!-- ================================================================ FOOTER -->"):
               index.index("<script src=\"assets/site.js\"></script>")]

HEAD = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} – BIZ Geo</title>
<meta name="description" content="{desc}">
<link rel="alternate" hreflang="de" href="https://biz-geo.ch/{slug}">
<link rel="alternate" hreflang="fr" href="https://biz-geo.ch/fr/{slug}">
<link rel="alternate" hreflang="it" href="https://biz-geo.ch/it/{slug}">
<link rel="icon" type="image/png" sizes="256x256" href="assets/favicon.png">
<link rel="apple-touch-icon" href="assets/favicon.png">
<link rel="stylesheet" href="assets/styles.css">
<link rel="stylesheet" href="assets/chatbot.css">
</head>
<body>
"""

TAIL = ('<script src="assets/site.js"></script>\n'
        '<script src="assets/chatbot.js"></script>\n</body>\n</html>\n')


# Dokumente in der Sprache der Region (eigene PDFs in assets/dokumente/, QSK-Dokumente beim Trägerverein).
# Wo es keine Fassung gibt, bleibt die deutsche (z. B. Teilnahmebedingungen und Antrag auf Italienisch).
# Die Links im deutschen Quelltext unten (PO, WL, …) werden für FR/IT durch die Fassung der Region ersetzt.
_TV = {"de": "https://www.berufsbildung-geomatik.ch", "fr": "https://www.formation-geomatique.ch",
       "it": "https://www.formazione-geomatica.ch"}
PO = _TV["de"] + "/fileadmin/documents/Weiterbildung/QSK/PO_BP_Geomatiktechniker_d_genehmigt_20-05-2015.pdf"
PO_2026 = (_TV["de"] + "/fileadmin/documents/Weiterbildung/Berufspr%C3%BCfung/"
           "Berufspr%C3%BCfung_Geomatiktechnikerin_Geomatiktechniker_%C3%84nderung_01.10.2026.pdf")
WL = _TV["de"] + "/fileadmin/documents/Weiterbildung/QSK/Wegleitung_Geomatiktechniker_d.pdf"
QSK_SEITE = _TV["de"] + "/de/weiterbildung/kommission-fuer-qualitaetssicherung-qsk.html"
PORTAL = "https://portal.tv-geo.ch/"
SBFI = "https://www.sbfi.admin.ch/de/bundesbeitraege-fuer-kurse-die-auf-eidgenoessische-pruefungen-vorbereiten"
# Ferienplan der Baugewerblichen Berufsschule Zürich (gilt 2026–2028; danach neue Datei auf bbzh.ch)
FERIENPLAN = "https://www.bbzh.ch/wp-content/uploads/2026/01/Ferienplan_2026_2028_Homepage.pdf"
DOKUMENTE = {
    "fr": {"assets/dokumente/teilnahmebedingungen-de.pdf": "assets/dokumente/teilnahmebedingungen-fr.pdf",
           "assets/dokumente/antrag-gleichwertigkeit-de.pdf": "assets/dokumente/antrag-gleichwertigkeit-fr.pdf",
           PO: _TV["fr"] + "/fileadmin/documents/Weiterbildung/QSK/PO_BP_Geomatiktechniker_f_genehmigt_20.05.2015.pdf",
           PO_2026: _TV["fr"] + ("/fileadmin/documents/Weiterbildung/Berufspr%C3%BCfung/L_examen_professionnel_de_"
                                 "technicienne_en_g%C3%A9omatique_technicien_en_g%C3%A9omatique_Modification_01.10.2026.pdf"),
           WL: _TV["fr"] + "/fileadmin/documents/Weiterbildung/QSK/Wegleitung_Geomatiktechniker_f_01.pdf",
           QSK_SEITE: _TV["fr"] + "/formation-continue/commission-dassurance-qualite-c-aq.html",
           f'"{PORTAL}"': f'"{PORTAL}?lang=FR"',
           SBFI: "https://www.sbfi.admin.ch/fr/subventions-federales-pour-cours-preparatoires-aux-examens-federaux"},
    "it": {PO: _TV["it"] + "/fileadmin/documents/Weiterbildung/QSK/PO_BP_Geomatiktechniker_i_genehmigt_20.05.2015.pdf",
           PO_2026: _TV["it"] + ("/fileadmin/documents/Weiterbildung/Berufspr%C3%BCfung/L_esame_federale_di_professione_"
                                 "di_tecnica_in_geomatica_tecnico_in_geomatica_Modifica_01.10.2026.pdf"),
           WL: _TV["it"] + "/fileadmin/documents/Weiterbildung/QSK/Wegleitung_i.pdf",
           QSK_SEITE: _TV["it"] + "/formazione-continua/commissione-di-garanzia-della-qualita-c-gq.html",
           f'"{PORTAL}"': f'"{PORTAL}?lang=IT"',
           SBFI: "https://www.sbfi.admin.ch/it/contributi-per-i-corsi-di-preparazione-agli-esami-federali"},
}


def page(slug, title, desc, body):
    html = (HEAD.format(title=title, desc=desc, slug=slug) + HEADER + '<main id="inhalt">\n' + body
            + "</main>\n\n" + FOOTER + TAIL)
    for de, ersatz in DOKUMENTE.get(daten.REGION, {}).items():
        html = html.replace(de, ersatz)
    (ROOT / slug).write_text(html, encoding="utf-8")
    print("geschrieben:", slug)


def hero(eyebrow, h1, lead, actions=""):
    return f"""
<section class="hero">
  <div class="wrap">
    <p class="breadcrumb"><a href="index.html">Start</a> &nbsp;/&nbsp; {eyebrow}</p>
    <h1 style="font-size:var(--step-3)">{h1}</h1>
    <p class="hero__claim">{lead}</p>
    {f'<div class="hero__actions">{actions}</div>' if actions else ''}
  </div>
</section>
"""


def module_card(kind, code, title, meta, anchor, bild):
    """Modulkachel mit dem Original-Eyecatcher, verlinkt auf die Detailseite.

    Die Eyecatcher-Grafik bringt die Flächenfarbe nach CD-Regel bereits mit
    (Basismodule Greige, Wahlmodule Secondary Navy); die Kachel führt sie fort.
    Die Unterschrift (meta) wird nur ausgegeben, wenn sie gesetzt ist.
    """
    key, code = code, f"{daten.t('modul')} {code}"
    meta_html = f'\n          <span class="module__meta">{meta}</span>' if meta else ""
    return f"""      <a class="module module--{kind}" id="{anchor}" href="modul-{key.lower()}.html">
        <img class="module__icon" src="assets/eyecatcher/{bild}.png" alt="{daten.t('eyecatcher_modul')} {key} – {title}" loading="lazy">
        <span class="module__body">
          <span class="module__code">{code}</span>
          <span class="module__title">{title}</span>{meta_html}
        </span>
      </a>
"""


# --------------------------------------------------------------- FACHAUSWEIS
basis = [(m["code"], esc(m["title"]), k) for k, m in MODULE.items() if m["kind"] == "basis"]
wahl = [(m["code"], esc(m["title"]), k) for k, m in MODULE.items() if m["kind"] == "wahl"]

fa_body = hero(
    "Eidg. Fachausweis",
    "Eidg. Fachausweis Geomatiktechnik",
    "Der berufsbegleitende Lehrgang qualifiziert Fachleute der Geomatik für anspruchsvolle "
    "Aufgaben in Vermessung, Geoinformation und Bauwesen – mit eidgenössisch anerkanntem Abschluss.",
    '<a class="btn btn--primary" href="anmeldung.html">Zur Anmeldung</a>'
    '<a class="btn btn--ghost" href="#ablauf">Ablauf ansehen</a>') + """
<section class="section" id="ueberblick">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Auf einen Blick</p>
        <h2 style="font-size:var(--step-2)">Aufbau, Dauer, Kosten</h2>
        <p class="lead">Alle Eckdaten, die vor der Anmeldung zählen – ohne Suchen.</p>
      </div>
      <div class="grid" style="gap:0">
        <div class="filelist">
          <ul class="filelist">
            <li><strong>Aufbau</strong><br><span>5 Basismodule + mind. 5 Wahlmodule + Abschlussarbeit</span></li>
            <li><strong>Dauer</strong><br><span>Rund 2 Jahre berufsbegleitend</span></li>
            <li><strong>Unterricht</strong><br><span>Präsenzkurse primär in Zürich oder Zug, viele Kurstage online</span></li>
            <li><strong>Kosten</strong><br><span>Modulpreise auf den Modulseiten; <a href=\"""" + SBFI + """\" target="_blank" rel="noopener">Bundesbeiträge</a> möglich</span></li>
            <li><strong>Voraussetzungen</strong><br><span>EFZ Geomatiker/in oder gleichwertige Qualifikation mit Berufspraxis</span></li>
            <li><strong>Abschluss</strong><br><span>Eidg. Fachausweis nach bestandener Berufsprüfung</span></li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section section--greige" id="basismodule">
  <div class="wrap">
    <p class="eyebrow">Pflichtteil</p>
    <h2 style="font-size:var(--step-2)">Basismodule</h2>
    <p class="lead mb-3">Die gemeinsame Grundlage für alle Teilnehmenden.</p>
    <div class="grid grid--4">
""" + "".join(module_card("basis", c, t, "", a, MODULE[a]["bild"]) for c, t, a in basis) + """
    </div>
  </div>
</section>

<section class="section" id="wahlmodule">
  <div class="wrap">
    <p class="eyebrow">Vertiefung</p>
    <h2 style="font-size:var(--step-2)">Wahlmodule</h2>
    <p class="lead mb-3">
      Mindestens fünf Wahlmodule werden für den Fachausweis angerechnet. Jedes Wahlmodul ist
      auch einzeln als Weiterbildung buchbar.
    </p>
    <div class="grid grid--4">
""" + "".join(module_card("wahl", c, t, "", a, MODULE[a]["bild"]) for c, t, a in wahl) + """
    </div>
    <p class="note mt-2">
      Wahlmodule ohne garantierte Durchführung finden vorbehaltlich einer ausreichenden Zahl
      von Anmeldungen statt.
    </p>
  </div>
</section>

<section class="section section--greige" id="regeln">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Gut zu wissen</p>
        <h2 style="font-size:var(--step-2)">Regeln im Lehrgang</h2>
        <p class="lead">Was für Planung, Anmeldung und Modulprüfungen gilt.</p>
      </div>
      <ul class="filelist">
        <li><strong>Modulprüfungen</strong><br><span>Jedes Modul schliesst mit einer Modulprüfung ab; bestanden ab Note 4, gültig während sechs Jahren.</span></li>
        <li><strong>Lehrgangsstart</strong><br><span>Die Basismodule starten jeweils im August und dauern bis Juli des Folgejahres. Die Studienplätze sind beschränkt.</span></li>
        <li><strong>Wahlmodule</strong><br><span>Am besten nach den Basismodulen besuchen. Bei der Anmeldung den Klassencode angeben, z. B. S1-27.</span></li>
        <li><strong>Planung</strong><br><span>Mindestens zwei Jahre einplanen. Für die Ferienplanung gilt der <a href=\"""" + FERIENPLAN + """\" target="_blank" rel="noopener">Ferienplan des Kantons Zürich</a>.</span></li>
        <li><strong>Technik</strong><br><span>Persönlicher Laptop erforderlich; die GIS-Module benötigen Windows.</span></li>
        <li><strong>Berufsprüfung</strong><br><span>Anmeldung jeweils sechs Monate vor Prüfungsbeginn; bis dahin müssen alle gültigen Modulabschlüsse vorliegen.</span></li>
      </ul>
    </div>
  </div>
</section>

<section class="section section--dark" id="ablauf">
  <div class="wrap">
    <p class="eyebrow">In fünf Schritten</p>
    <h2 style="font-size:var(--step-2)">Weg zum Abschluss</h2>
    <ol class="steps mt-2" style="max-width:70ch">
      <li><div><h3>Beratung und Standortbestimmung</h3><p>Wir klären mit Ihnen Voraussetzungen, Anrechnungen und den passenden Einstiegszeitpunkt.</p></div></li>
      <li><div><h3>Anmeldung zum Lehrgang</h3><p>Anmeldung online; Aufnahme auf die Warteliste, falls ein Modul ausgebucht ist.</p></div></li>
      <li><div><h3>Basismodule absolvieren</h3><p>Fünf Module mit je einem Modulabschluss.</p></div></li>
      <li><div><h3>Wahlmodule vertiefen</h3><p>Mindestens fünf Module nach fachlichem Schwerpunkt.</p></div></li>
      <li><div><h3>Abschlussarbeit und Berufsprüfung</h3><p>Anmeldung zur eidg. Berufsprüfung über die Qualitätssicherungskommission (QSK).</p></div></li>
    </ol>
  </div>
</section>

<section class="section section--greige" id="berufspruefung">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Abschluss</p>
        <h2 style="font-size:var(--step-2)">Berufsprüfung</h2>
        <p class="lead">
          Der Lehrgang schliesst mit der eidgenössischen Berufsprüfung Geomatiktechnik ab.
          Prüfungsordnung, Wegleitung und Durchführung verantwortet die
          Qualitätssicherungskommission (QSK).
        </p>
        <p><a class="card__link" href="ueber-uns.html#qsk">Mehr zur QSK &rarr;</a></p>
      </div>
      <div>
        <ul class="filelist">
          <li><a href=\"""" + PO + """\" target="_blank" rel="noopener">Prüfungsordnung</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + PO_2026 + """\" target="_blank" rel="noopener">Änderung der Prüfungsordnung vom 1. Oktober 2026</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + WL + """\" target="_blank" rel="noopener">Wegleitung zur Prüfungsordnung</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + PORTAL + """\" target="_blank" rel="noopener">Anmeldung Berufsprüfung</a> <span>Portal Trägerverein</span></li>
          <li><a href="assets/dokumente/teilnahmebedingungen-de.pdf" target="_blank" rel="noopener">Teilnahmebedingungen</a> <span>PDF</span></li>
          <li><a href="assets/dokumente/antrag-gleichwertigkeit-de.pdf" target="_blank" rel="noopener">Antrag Gleichwertigkeit Module</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + SBFI + """\" target="_blank" rel="noopener">Bundesbeiträge (SBFI)</a> <span>Finanzierung</span></li>
        </ul>
      </div>
    </div>
  </div>
</section>

<section class="section section--tight">
  <div class="wrap">
    <div class="cta">
      <div><h2>Fragen zum Lehrgang?</h2>
      <p style="margin:.5rem 0 0">Das Sekretariat berät Sie persönlich – auf Deutsch, Französisch oder Italienisch.</p></div>
      <a class="btn btn--primary" href="kontakt.html">Kontakt aufnehmen</a>
    </div>
  </div>
</section>
"""

page("fachausweis.html", "Eidg. Fachausweis Geomatiktechnik",
     "Aufbau, Dauer, Kosten, Voraussetzungen und Anmeldung zum Lehrgang Geomatiktechnik bei BIZ Geo.",
     fa_body)

# -------------------------------------------------------------- WEITERBILDUNG
# Fachgebiete und Kursangebot: _source/daten/fachgebiete.csv + kursangebot.csv
fields = [(esc(f["titel"]), esc(f["beschreibung"]), [esc(k) for k in f["kurse"]])
          for f in daten.fachgebiete()]

wb_body = hero(
    "Weiterbildung",
    "Weiterbildung und Einzelkurse",
    "Einzelne Module und Fachkurse – buchbar unabhängig vom Lehrgang. Für Fachleute, die "
    "gezielt eine Kompetenz aufbauen wollen, und für Betriebe, die ihr Team weiterbringen.",
    '<a class="btn btn--primary" href="anmeldung.html">Kurs buchen</a>') + """
<section class="section" id="fachgebiete">
  <div class="wrap">
    <p class="eyebrow">Kursangebot</p>
    <h2 style="font-size:var(--step-2)">Fachgebiete</h2>
    <p class="lead mb-3">""" + esc(daten.satz("fachgebiete_lead", n=len(fields))) + """</p>
    <div class="grid grid--3">
""" + "".join(f"""      <div class="card">
        <h3>{t}</h3><p>{d}</p>
        <div class="chips mt-2 mb-3">{"".join(f'<span class="chip">{k}</span>' for k in kurse)}</div>
      </div>
""" for t, d, kurse in fields) + """
    </div>
  </div>
</section>

<section class="section" id="kurse">
  <div class="wrap">
    <p class="eyebrow">Nächste Durchführungen</p>
    <h2 style="font-size:var(--step-2)">Aktuelle Kurse</h2>
    <div class="grid grid--3 mt-2">
""" + "".join(f"""      <a class="module module--{kind}" href="anmeldung.html">
        <img class="module__icon" src="assets/eyecatcher/{key}.png" alt="{daten.t('eyecatcher')} {key} – {t}" loading="lazy">
        <span class="module__body">
          <span class="module__code">{code}</span>
          <span class="module__title">{t}</span>
          <span class="module__meta">{meta}</span>
        </span>
      </a>
""" for key, kind, code, t, meta in [
    (kursbild(e), kursart(e),
     f"{daten.t('kurs')} {e['klasse']}" if e["klasse"] else daten.t("einzelkurs"), esc(e["titel"]),
     esc(" · ".join(x for x in (e["datum_lang"], e["ort"]) if x)))
    for e in KURSE
]) + ("" if KURSE else f'      <p class="grid__leer">{esc(daten.t("keine_kurse"))}</p>\n') + """
    </div>
  </div>
</section>

<section class="section" id="arbeitgeber">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Für Arbeitgeber und Berufsbildner</p>
        <h2 style="font-size:var(--step-2)">Für Arbeitgeber</h2>
        <p class="lead">
          Weiterbildung bei BIZ Geo ist auf den Schweizer Geomatikalltag zugeschnitten – von
          Fachleuten aus der Praxis, für die Praxis.
        </p>
      </div>
      <div class="grid" style="gap:1.25rem">
        <div class="audience"><h3>Berufsbegleitend</h3><p>Modulare Termine, planbar neben dem Tagesgeschäft.</p></div>
        <div class="audience"><h3>Anerkannt</h3><p>Module zahlen auf den eidg. Fachausweis ein.</p></div>
        <div class="audience"><h3>Gefördert</h3><p><a href=\"""" + SBFI + """\" target="_blank" rel="noopener">Bundesbeiträge</a> für die Vorbereitung auf die Berufsprüfung.</p></div>
        <div class="audience"><h3>Mehrsprachig</h3><p>Angebote in allen Sprachregionen der Schweiz.</p></div>
      </div>
    </div>
  </div>
</section>
"""

page("weiterbildung.html", "Weiterbildung und Einzelkurse",
     esc(daten.satz("weiterbildung_desc", n=len(fields))),
     wb_body)

# ------------------------------------------------------------ VERANSTALTUNGEN
# Termine: _source/daten/veranstaltungen.csv (vergangene werden beim Build ausgeblendet)
MON = daten.MONATE_KURZ[daten.REGION]


def event_items(events):
    """Kalender: Monatsüberschriften, gleiche Termine eines Monats als eine Serie."""
    if not events:
        return f'      <li class="events__leer">{esc(daten.t("keine_termine"))}</li>\n'
    out = ""
    for monat, serien in daten.termin_serien(events):
        out += f'      <li class="events__monat">{esc(monat)}</li>\n'
        out += "".join(f"""      <li>
        <span class="event__date"><b>{e["von"].day:02}</b><span>{MON[e["von"].month - 1]}</span></span>
        <span><span class="event__title">{esc(e["titel"])}</span><br><span class="event__meta">{esc(e["meta"])}</span></span>
        <span class="event__tag">{e["typ"]}</span>
      </li>
""" for e in serien)
    return out


def highlight_cards(items):
    out = ""
    for h in items:
        tag = (f'        <span class="event__tag" style="border-color:var(--geo-navy-2);color:var(--geo-navy-2);'
               f'margin-bottom:.6rem;display:inline-block">{daten.t("partner")} · {esc(h["partner"])}</span>\n') if h["partner"] else ""
        ort = f'        <p>{esc(h["ort"])}</p>\n' if h["mehrfach"] and h["ort"] else ""
        text = f'        <p>{esc(h["text"])}</p>\n' if h["text"] else ""
        out += (f'      <div class="card">\n{tag}        <h3>{esc(h["titel"])}</h3>\n{ort}'
                f'        <p>{esc(h["wann"])}</p>\n{text}      </div>\n')
    return out or f'      <p class="grid__leer">{esc(daten.t("keine_highlights"))}</p>\n'


va_body = hero(
    "Veranstaltungen",
    "Veranstaltungskalender",
    "Unterricht, Modulabschlüsse, Kurse, Fristen und Anlässe – alle Termine an einem Ort.") + """
<section class="section section--dark">
  <div class="wrap">
    <p class="eyebrow">Alle Termine</p>
    <h2 style="font-size:var(--step-2)">Kommende Veranstaltungen</h2>
    <ul class="events mt-2">
""" + event_items(EVENTS) + """
    </ul>
  </div>
</section>

<section class="section" id="highlights">
  <div class="wrap">
    <p class="eyebrow">Höhepunkte</p>
    <h2 style="font-size:var(--step-2)">Highlights</h2>
    <p class="lead mb-3">Ausgewählte Höhepunkte im Jahr – über den regulären Unterricht hinaus.
      Hier zeigen wir auch Hinweise unserer Partnerschulen.</p>
    <div class="grid grid--3">
""" + highlight_cards(HIGHLIGHTS) + """    </div>
  </div>
</section>
"""

page("veranstaltungen.html", "Veranstaltungskalender",
     "Alle Termine von BIZ Geo: Unterricht, Modulabschlüsse, Kurse, Anmeldefristen und Anlässe.",
     va_body)

# ----------------------------------------------------------------- ÜBER UNS
def initialen(name):
    teile = [t for t in re.split(r"[\s-]+", name) if t]
    return (teile[0][0] + (teile[-1][0] if len(teile) > 1 else "")).upper()


def team_html():
    """Team je Gruppe als Kacheln: Initialen (weiss auf Navy), Name, Funktion, Kontakt."""
    out = ""
    for gruppe, personen in daten.team():
        out += f'    <h3 class="team__gruppe">{esc(gruppe)}</h3>\n    <div class="team">\n'
        for p in personen:
            kontakt = []
            if p["email"]:
                kontakt.append(f'<a href="mailto:{esc(p["email"])}">{esc(p["email"])}</a>')
            if p["telefon"]:
                kontakt.append(f'<a href="tel:{re.sub(r"[^+0-9]", "", p["telefon"])}">{esc(p["telefon"])}</a>')
            kontakt_html = (f'\n          <p class="person__kontakt">{"<br>".join(kontakt)}</p>' if kontakt else "")
            out += (f'      <div class="person">\n'
                    f'        <span class="person__initialen" aria-hidden="true">{esc(initialen(p["name"]))}</span>\n'
                    f'        <div>\n          <h4 class="person__name">{esc(p["name"])}</h4>\n'
                    f'          <p class="person__funktion">{esc(p["funktion"])}</p>{kontakt_html}\n'
                    f'        </div>\n      </div>\n')
        out += '    </div>\n'
    return out


ub_body = hero(
    "Über uns",
    "BIZ Geo – Bildungszentrum Geomatik Schweiz",
    "Wir sind das nationale Kompetenzzentrum für die höhere Berufsbildung in der Geomatik – "
    "getragen von den Verbänden und der Branche, tätig in allen Sprachregionen.") + """
<section class="section" id="vision">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Unser Anspruch</p>
        <h2 style="font-size:var(--step-2)">Vision</h2>
        <p class="lead">
          Technisch engagiert für die Gestaltung der Umwelt: Geomatik macht den Raum verstehbar
          und planbar. Wir befähigen Fachleute, diesen Raum fachlich fundiert, digital und
          verantwortungsvoll mitzugestalten.
        </p>
      </div>
      <div class="grid" style="gap:1.25rem">
        <div class="audience"><h3>Praxisnah</h3><p>Dozierende aus Betrieben, Verwaltungen und Hochschulen.</p></div>
        <div class="audience"><h3>National</h3><p>Deutsch, Französisch und Italienisch – ein Zentrum für die ganze Schweiz.</p></div>
        <div class="audience"><h3>Anerkannt</h3><p>Eidgenössische Berufsprüfung, getragen von den Branchenverbänden.</p></div>
      </div>
    </div>
  </div>
</section>

<section class="section section--greige" id="team">
  <div class="wrap">
    <p class="eyebrow">Organisation</p>
    <h2 style="font-size:var(--step-2)">Team</h2>
""" + team_html() + """  </div>
</section>

<section class="section" id="qsk">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">QSK</p>
        <h2 style="font-size:var(--step-2)">Qualitätssicherungskommission</h2>
        <p class="lead">
          Die QSK verantwortet die eidgenössische Berufsprüfung Geomatiktechnik: Reglement,
          Wegleitung, Prüfungsdurchführung und Qualitätssicherung.
        </p>
      </div>
      <div>
        <ul class="filelist">
          <li><a href=\"""" + PO + """\" target="_blank" rel="noopener">Prüfungsordnung Berufsprüfung Geomatiktechnik</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + PO_2026 + """\" target="_blank" rel="noopener">Änderung der Prüfungsordnung vom 1. Oktober 2026</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + WL + """\" target="_blank" rel="noopener">Wegleitung zur Prüfungsordnung</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + PORTAL + """\" target="_blank" rel="noopener">Anmeldung Berufsprüfung (QSK)</a> <span>Portal Trägerverein</span></li>
          <li><a href="assets/dokumente/antrag-gleichwertigkeit-de.pdf" target="_blank" rel="noopener">Antrag Gleichwertigkeit Module</a> <span>PDF · QSK</span></li>
          <li><a href=\"""" + QSK_SEITE + """\" target="_blank" rel="noopener">QSK beim Trägerverein</a> <span>Website</span></li>
        </ul>
      </div>
    </div>
  </div>
</section>

<section class="section section--dark" id="partner">
  <div class="wrap">
    <p class="eyebrow">Netzwerk</p>
    <h2 style="font-size:var(--step-2)">Partnerschaften</h2>
    <p class="lead mb-3">
      BIZ Geo arbeitet eng mit Verbänden, Behörden und Bildungspartnern zusammen – unter anderem
      mit dem SBFI und den Trägerorganisationen der Geomatikberufe.
    </p>
    <div class="grid grid--4">
      <div class="card"><h3>Trägerverbände</h3><p>Fachliche Verankerung und Qualitätssicherung.</p></div>
      <div class="card"><h3>SBFI</h3><p>Eidgenössische Anerkennung und Subventionierung.</p></div>
      <div class="card"><h3>Geounity</h3><p>Branchenplattform und Nachwuchsförderung.</p></div>
      <div class="card"><h3>Bildungspartner</h3><p>Kooperationen mit Schulen und Hochschulen.</p></div>
    </div>
  </div>
</section>
"""

page("ueber-uns.html", "Über uns", "BIZ Geo – Vision, Team, Qualitätssicherungskommission und Partnerschaften.", ub_body)

# ----------------------------------------------------------------- ANMELDUNG
an_body = hero(
    "Anmeldung",
    "Anmeldung",
    "Für den gesamten Lehrgang, für einzelne Module oder für Einzelkurse – die Anmeldung läuft online.") + """
<section class="section">
  <div class="wrap">
    <h2 class="sr-only">Was möchten Sie buchen?</h2>
    <div class="grid grid--3">
      <div class="card">
        <h3>Lehrgang Geomatiktechnik</h3>
        <p>Anmeldung für den gesamten Lehrgang inkl. Basismodule.</p>
        <a class="card__link" href="#formular">Zum Formular →</a>
      </div>
      <div class="card">
        <h3>Einzelne Module</h3>
        <p>Basis- oder Wahlmodule separat buchen, mit Anrechnung an den Fachausweis.</p>
        <a class="card__link" href="#formular">Zum Formular →</a>
      </div>
      <div class="card">
        <h3>Berufsprüfung (QSK)</h3>
        <p>Anmeldung zur eidgenössischen Berufsprüfung über die Qualitätssicherungskommission.</p>
        <a class="card__link" href="ueber-uns.html#qsk">Zur QSK →</a>
      </div>
    </div>
  </div>
</section>

<section class="section section--greige" id="formular">
  <div class="wrap" style="max-width:760px">
    <p class="eyebrow">Formular</p>
    <h2 style="font-size:var(--step-2)">Anmeldung erfassen</h2>
    <p class="lead">
      Bitte füllen Sie das folgende Formular aus, um sich anzumelden.
    </p>
    <iframe
      src="https://forms.cloud.microsoft/Pages/ResponsePage.aspx?id=8_apS4QoKkW1z8WV9_7Cg9t2AP5fxhJOlEjgGGekZg9UQU9YMEMwR0RIQ01EUUlZTTVRSVhHUzhSTy4u"
      title="Anmeldeformular"
      style="width:100%;min-height:900px;border:0"
      allowfullscreen
      loading="lazy">
    </iframe>
  </div>
</section>
"""
# Formular in der Sprache der Region öffnen (Microsoft Forms ist DE/FR/IT/EN übersetzt)
an_body = an_body.replace("Ty4u\"", "Ty4u&amp;lang=" + {"de": "de-DE", "fr": "fr-FR", "it": "it-IT"}[daten.REGION] + "\"")
page("anmeldung.html", "Anmeldung", "Anmeldung zum Lehrgang, zu einzelnen Modulen und zu Einzelkursen bei BIZ Geo.", an_body)

# ------------------------------------------------------------------- KONTAKT
ko_body = hero(
    "Kontakt",
    "Kontakt",
    "Das Sekretariat beantwortet Fragen zu Lehrgang, Kursen und Anmeldung – auf Deutsch, "
    "Französisch und Italienisch.") + """
<section class="section">
  <div class="wrap">
    <div class="grid grid--2">
      <div>
        <p class="eyebrow">Sekretariat</p>
        <h2 style="font-size:var(--step-2)">Bildungszentrum Geomatik Schweiz</h2>
        <p>
          Franziska André<br>
          Ringoldswilstrasse 228<br>
          3656 Tschingel
        </p>
        <p>
          Tel. <a href="tel:+41786741377">+41 78 674 13 77</a><br>
          E-Mail <a href="mailto:franziska.andre@biz-geo.ch">franziska.andre@biz-geo.ch</a>
        </p>
      </div>
      <div class="card">
        <h3>Regionale Ansprechpersonen</h3>
        <p><strong>Romandie</strong><br>Loane Berset, Sekretariat Romandie<br>Hauterive NE<br>
          <a href="mailto:loane.berset@biz-geo.ch">loane.berset@biz-geo.ch</a></p>
        <p><strong>Ticino</strong><br>Ladina Rauch, Sekretariat Tessin<br>via Brunari 5, 6500 Bellinzona<br>
          <a href="mailto:ladina.rauch@biz-geo.ch">ladina.rauch@biz-geo.ch</a></p>
      </div>
    </div>
  </div>
</section>
"""
page("kontakt.html", "Kontakt", "Kontakt zum Sekretariat des Bildungszentrums Geomatik Schweiz.", ko_body)

# ---------------------------------------------------------------- DATENSCHUTZ
ds_body = hero("Datenschutz", "Datenschutzerklärung",
               "Informationen zur Bearbeitung von Personendaten auf biz-geo.ch.") + """
<section class="section">
  <div class="wrap rechtstext">
""" + (pathlib.Path(__file__).parent / "datenschutz" / f"{daten.REGION}.html").read_text(encoding="utf-8") + """
  </div>
</section>
"""
page("datenschutz.html", "Datenschutz", "Datenschutzerklärung von BIZ Geo.", ds_body)

# ----------------------------------------------------------------- IMPRESSUM
# Text je Sprache in _build/impressum/<region>.html (Angaben gemäss Handelsregister)
im_body = hero("Impressum", "Impressum", "Angaben zur Betreiberin dieser Website.") + """
<section class="section">
  <div class="wrap rechtstext">
""" + (pathlib.Path(__file__).parent / "impressum" / f"{daten.REGION}.html").read_text(encoding="utf-8") + """
  </div>
</section>
"""
page("impressum.html", "Impressum", "Impressum von BIZ Geo: Betreiberin, Adresse und Handelsregister.", im_body)

print("\nFertig.")
