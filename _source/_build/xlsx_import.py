#!/usr/bin/env python3
"""Überträgt die gepflegte Excel-Datei einer Region in die CSV-Dateien für den Build.

    python3 _source/_build/xlsx_import.py               # alle Regionen (de, fr, it)
    python3 _source/_build/xlsx_import.py --region fr   # nur eine Region
    python3 _source/_build/xlsx_import.py --bericht bericht.md   # zusätzlich Markdown-Bericht

Quelle: _source/daten/<region>/inhalte.xlsx mit den Blättern «Module», «Kurse»,
«Fachgebiete» und «Termine». Ziel: module.csv, fachgebiete.csv, kursangebot.csv,
veranstaltungen.csv und kurse.csv (alle Kursdetails) im selben Ordner. Die CSV-Dateien
werden vollständig neu geschrieben – sie nicht von Hand ändern.

Fehler (fehlende Pflichtfelder, unbekannte Module, ungültige Daten) brechen mit
Exit-Code 1 ab; Hinweise werden nur gemeldet. Benötigt openpyxl.
"""
import argparse, csv, datetime, io, pathlib, re, sys, unicodedata

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGIONEN = ("de", "fr", "it")
# Modulcodes: B/S (Deutschschweiz, Romandie), O/F (Ticino), z. B. B1, S10, O3, F9
CODE_MUSTER = re.compile(r"\s*([BSOF]\d{1,2})\b", re.I)
# Eyecatcher-Bilder: Gross-/Kleinschreibung in der Spalte «Bild» egal («b5n» findet B5n.png)
BILDER = {p.stem.upper(): p.stem for p in (ROOT / "assets" / "eyecatcher").glob("*.png")}
TYPEN = {
    "Unterricht": ("unterricht", "enseignement", "lezione", "lezioni"),
    "Kurs": ("kurs", "cours", "corso"),
    "Prüfung": ("prüfung", "pruefung", "examen", "esame"),
    "Anlass": ("anlass", "événement", "evenement", "evento"),
    "Frist": ("frist", "délai", "delai", "scadenza"),
    "Highlight": ("highlight", "temps fort"),
}

# Spalten je Blatt: interner Name -> (Spaltentitel im Excel, Pflicht?)
SPALTEN = {
    "Module": {
        "code": ("Code", True), "titel": ("Titel", True), "art": ("Modultyp", True),
        "lektionen": ("Lektionen", False), "kosten": ("Kosten CHF", True), "bild": ("Bild", False),
        "kurzbeschreibung": ("Kurzbeschreibung", False), "kompetenzen": ("Kompetenzen", False),
        "voraussetzungen": ("Voraussetzungen", False), "quelle": ("Modulseite (Quelle)", False),
    },
    "Kurse": {
        "modul": ("Modul", False), "fachgebiet": ("Fachgebiet", False), "kurs": ("Kurstitel", True),
        "beschreibung": ("Beschreibung", False), "voraussetzungen": ("Voraussetzungen", False),
        "ziel": ("Ziel", False), "inhalt": ("Inhalt", False),
        "lektionen": ("Unterrichtszeit (Lektionen)", False), "kosten": ("Kurskosten", False),
        "quelle": ("Kursseite (Quelle)", False), "bemerkung": ("Bemerkung", False),
    },
    "Fachgebiete": {
        "id": ("ID", True), "titel": ("Titel", True), "beschreibung": ("Beschreibung", False),
    },
    "Termine": {
        "datum": ("Datum", True), "bis": ("Bis", False), "zeit": ("Zeit", False), "ort": ("Ort", False),
        "typ": ("Typ", True), "klasse": ("Klasse", False), "modul": ("Modul", False),
        "partner": ("Partner", False), "startseite": ("Startseite", False),
        "highlight": ("Highlight", False), "titel": ("Titel", True), "text": ("Text", False),
    },
    "Team": {
        "gruppe": ("Gruppe", True), "name": ("Name", True), "funktion": ("Funktion", True),
        "email": ("E-Mail", False), "telefon": ("Telefon", False),
    },
}


class Pruefung:
    def __init__(self, region):
        self.region, self.fehler, self.hinweise = region, [], []

    def fehler_(self, wo, text):
        self.fehler.append(f"{wo}: {text}")

    def hinweis(self, wo, text):
        self.hinweise.append(f"{wo}: {text}")


# ------------------------------------------------------------------ Hilfen
def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(s or ""))).strip().casefold()


def text(wert):
    """Zellwert als bereinigter Text (Zeilenumbrüche bleiben erhalten)."""
    if wert is None:
        return ""
    if isinstance(wert, float) and wert.is_integer():
        wert = int(wert)
    s = unicodedata.normalize("NFC", str(wert)).replace("\r\n", "\n").replace("_x000D_", "")
    return "\n".join(z.strip() for z in s.split("\n")).strip()


def zeilen_liste(wert):
    """Eine Angabe pro Zeile (führende «- » oder «• » werden entfernt) -> Liste."""
    out = []
    for z in text(wert).split("\n"):
        z = re.sub(r"^[-•–]\s*", "", z).strip()
        if z:
            out.append(z)
    return out


def zahl(wert):
    """Erste Zahl im Wert: «CHF 1'600.-» -> 1600, «24 (3 Tage)» -> 24."""
    if isinstance(wert, (int, float)):
        return int(wert)
    m = re.search(r"\d[\d']*", text(wert))
    return int(m.group().replace("'", "")) if m else None


def datum(wert):
    if isinstance(wert, datetime.datetime):
        return wert.date()
    if isinstance(wert, datetime.date):
        return wert
    s = text(wert)
    for f in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def zeit(wert):
    if isinstance(wert, datetime.time):
        return wert.strftime("%H:%M")
    if isinstance(wert, datetime.datetime):
        return wert.strftime("%H:%M")
    return re.sub(r"\s*[–-]\s*", " – ", text(wert))


def ja(wert):
    return "ja" if norm(wert) in ("ja", "x", "1", "true", "wahr", "oui", "si", "sì") else ""


def modulcode(wert):
    """«B1», «s10» oder «B1 Persönliche Kompetenzen» -> «B1»."""
    m = CODE_MUSTER.match(text(wert))
    return m.group(1).upper() if m else ""


def blatt(wb, name, p):
    """Liest ein Blatt als Liste von dicts; prüft die Spaltentitel."""
    if name not in wb.sheetnames:
        p.fehler_(f"Blatt «{name}»", "fehlt")
        return []
    ws = wb[name]
    kopf = [norm(c.value) for c in ws[1]]
    spalten = {}
    for key, (titel, pflicht) in SPALTEN[name].items():
        if norm(titel) in kopf:
            spalten[key] = kopf.index(norm(titel))
        elif pflicht:
            p.fehler_(f"Blatt «{name}»", f"Spalte «{titel}» fehlt")
    zeilen = []
    for nr, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not any(v not in (None, "") for v in row):
            continue
        z = {k: (row[i] if i < len(row) else None) for k, i in spalten.items()}
        z["_wo"] = f"{name}, Zeile {nr}"
        zeilen.append(z)
    return zeilen


def sortierschluessel(s):
    s = unicodedata.normalize("NFD", s.casefold())
    return "".join(c for c in s if not unicodedata.combining(c))


# ------------------------------------------------------------------ Import
def importieren(region):
    p = Pruefung(region)
    ordner = ROOT / "daten" / region
    quelle = ordner / "inhalte.xlsx"
    if not quelle.exists():
        p.fehler_(str(quelle.relative_to(ROOT)), "Datei fehlt")
        return p, {}
    wb = openpyxl.load_workbook(quelle, data_only=True)

    # Fachgebiete
    fachgebiete, fg_ids, fg_titel = [], set(), {}
    for z in blatt(wb, "Fachgebiete", p):
        fid, titel = norm(z.get("id")).replace(" ", "-"), text(z.get("titel"))
        if not fid or not titel:
            p.fehler_(z["_wo"], "ID und Titel sind Pflicht")
            continue
        if fid in fg_ids:
            p.fehler_(z["_wo"], f"ID «{fid}» doppelt")
        fg_ids.add(fid)
        fg_titel[norm(titel)] = fid
        fachgebiete.append([fid, titel, text(z.get("beschreibung"))])

    # Kurse
    kurse, kurse_je_modul, angebot = [], {}, {}
    for z in blatt(wb, "Kurse", p):
        kurs = text(z.get("kurs"))
        if not kurs:
            p.fehler_(z["_wo"], "Kurstitel fehlt")
            continue
        code = modulcode(z.get("modul"))
        if text(z.get("modul")) and not code:
            p.fehler_(z["_wo"], f"Modul «{text(z.get('modul'))}» unbekannt (erwartet Code wie B1, S10, O3, F9)")
        fg_wert = text(z.get("fachgebiet"))
        fid = ""
        if fg_wert:
            fid = norm(fg_wert).replace(" ", "-") if norm(fg_wert).replace(" ", "-") in fg_ids \
                else fg_titel.get(norm(fg_wert), "")
            if not fid:
                p.fehler_(z["_wo"], f"Fachgebiet «{fg_wert}» steht nicht im Blatt «Fachgebiete»")
        if not text(z.get("modul")) and not fg_wert:
            p.hinweis(z["_wo"], f"«{kurs}» hat weder Modul noch Fachgebiet und erscheint nirgends")
        if code:
            kurse_je_modul.setdefault(code, []).append(kurs)
        if fid:
            angebot.setdefault(fid, []).append(kurs)
        kurse.append([code, fid, kurs, text(z.get("beschreibung")), text(z.get("voraussetzungen")),
                      text(z.get("ziel")), text(z.get("inhalt")), zahl(z.get("lektionen")) or "",
                      zahl(z.get("kosten")) or "", text(z.get("quelle")), text(z.get("bemerkung"))])

    # Module
    module, gesehen, ohne_lektionen = [], set(), []
    for z in blatt(wb, "Module", p):
        code = modulcode(z.get("code"))
        if not code:
            p.fehler_(z["_wo"], f"Code «{text(z.get('code'))}» ungültig (erwartet z. B. B1, S10, O3, F9)")
            continue
        if code in gesehen:
            p.fehler_(z["_wo"], f"Modul {code} doppelt")
        gesehen.add(code)
        titel, art = text(z.get("titel")), text(z.get("art"))
        if not titel:
            p.fehler_(z["_wo"], f"Titel von {code} fehlt")
        if not art:
            p.fehler_(z["_wo"], f"Modultyp von {code} fehlt")
        lek, kosten = zahl(z.get("lektionen")), zahl(z.get("kosten"))
        if lek is None:
            ohne_lektionen.append(code)
        bild = text(z.get("bild")).upper() or code
        if bild not in BILDER:
            p.fehler_(z["_wo"], f"Bild «{bild}» gibt es nicht (vorhanden: {', '.join(sorted(BILDER.values()))})")
        bild = BILDER.get(bild, bild)
        if kosten is None:
            p.fehler_(z["_wo"], f"Kosten von {code} fehlen oder sind keine Zahl")
        if not kurse_je_modul.get(code):
            p.hinweis(z["_wo"], f"Modul {code} hat im Blatt «Kurse» keine Kurse")
        module.append([code, art, lek or "", kosten or "", titel, text(z.get("kurzbeschreibung")),
                       " | ".join(zeilen_liste(z.get("kompetenzen"))),
                       " | ".join(zeilen_liste(z.get("voraussetzungen"))),
                       " | ".join(kurse_je_modul.get(code, [])), bild])
    if ohne_lektionen:
        p.hinweis("Blatt «Module»", f"ohne Lektionen (auf der Modulseite weggelassen): {', '.join(ohne_lektionen)}")
    for code in kurse_je_modul:
        if code not in gesehen:
            p.fehler_("Blatt «Kurse»", f"Kurse verweisen auf Modul {code}, das im Blatt «Module» fehlt")

    # Termine
    termine = []
    heute = datetime.date.today()
    for z in blatt(wb, "Termine", p):
        von, bis = datum(z.get("datum")), datum(z.get("bis")) if z.get("bis") not in (None, "") else None
        titel = text(z.get("titel"))
        if not von:
            p.fehler_(z["_wo"], f"Datum «{text(z.get('datum'))}» ungültig (erwartet TT.MM.JJJJ)")
            continue
        if z.get("bis") not in (None, "") and not bis:
            p.fehler_(z["_wo"], f"Bis-Datum «{text(z.get('bis'))}» ungültig")
        if bis and bis < von:
            p.fehler_(z["_wo"], "Bis-Datum liegt vor dem Datum")
        if not titel:
            p.fehler_(z["_wo"], "Titel fehlt")
        typ = next((n for n, v in TYPEN.items() if norm(z.get("typ")) in v), None)
        if not typ:
            p.fehler_(z["_wo"], f"Typ «{text(z.get('typ'))}» unbekannt")
        modul = modulcode(z.get("modul"))
        termine.append([von.strftime("%d.%m.%Y"), bis.strftime("%d.%m.%Y") if bis else "", zeit(z.get("zeit")),
                        text(z.get("ort")), text(z.get("typ")), text(z.get("klasse")), modul,
                        text(z.get("partner")), ja(z.get("startseite")), ja(z.get("highlight")),
                        titel, text(z.get("text"))])
    termine.sort(key=lambda r: (r[0][6:], r[0][3:5], r[0][:2]))
    vergangen = sum(1 for r in termine if datum(r[1] or r[0]) < heute)
    if vergangen:
        p.hinweis("Blatt «Termine»", f"{vergangen} vergangene Termine werden nicht angezeigt (dürfen stehen bleiben)")

    # Team (Reihenfolge der Zeilen = Reihenfolge auf der Website, Gruppen in der Reihenfolge ihres ersten Auftretens)
    team = []
    for z in blatt(wb, "Team", p):
        name, funktion, gruppe = text(z.get("name")), text(z.get("funktion")), text(z.get("gruppe"))
        if not name or not funktion or not gruppe:
            p.fehler_(z["_wo"], "Gruppe, Name und Funktion sind Pflicht")
            continue
        email = text(z.get("email"))
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email, re.I):
            p.fehler_(z["_wo"], f"E-Mail «{email}» ungültig")
        telefon = text(z.get("telefon"))
        if telefon and not re.fullmatch(r"[+\d][\d ()/-]{6,}", telefon):
            p.fehler_(z["_wo"], f"Telefon «{telefon}» ungültig (z. B. +41 78 674 13 77)")
        team.append([gruppe, name, funktion, email, telefon])

    dateien = {
        "module.csv": (["code", "art", "lektionen", "kosten_chf", "titel", "kurzbeschreibung",
                        "kompetenzen", "voraussetzungen", "kurse", "bild"], module),
        "fachgebiete.csv": (["id", "titel", "beschreibung"], fachgebiete),
        "kursangebot.csv": (["fachgebiet", "kurs"],
                            [[fid, k] for fid, _, _ in fachgebiete
                             for k in sorted(angebot.get(fid, []), key=sortierschluessel)]),
        "veranstaltungen.csv": (["datum", "bis", "zeit", "ort", "typ", "klasse", "modul", "partner",
                                 "startseite", "highlight", "titel", "text"], termine),
        "kurse.csv": (["modul", "fachgebiet", "kurs", "beschreibung", "voraussetzungen", "ziel", "inhalt",
                       "lektionen", "kosten_chf", "quelle", "bemerkung"], kurse),
        "team.csv": (["gruppe", "name", "funktion", "email", "telefon"], team),
    }
    p.zahlen = {"Module": len(module), "Kurse": len(kurse), "Fachgebiete": len(fachgebiete), "Team": len(team),
                "Termine": len(termine), "kommende Termine": sum(
                    1 for r in termine if datum(r[1] or r[0]) >= heute)}
    return p, dateien


def csv_text(kopf, zeilen):
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    w.writerow(kopf)
    w.writerows(zeilen)
    return "﻿" + buf.getvalue()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--region", choices=REGIONEN)
    ap.add_argument("--bericht", help="Markdown-Bericht in diese Datei schreiben")
    ap.add_argument("--pruefen", action="store_true", help="nur prüfen, keine CSV schreiben")
    args = ap.parse_args()

    bericht, fehler_gesamt = ["### Import der Excel-Dateien", ""], 0
    for region in ([args.region] if args.region else REGIONEN):
        p, dateien = importieren(region)
        geaendert = []
        if not p.fehler and not args.pruefen:
            for name, (kopf, zeilen) in dateien.items():
                pfad = ROOT / "daten" / region / name
                neu = csv_text(kopf, zeilen)
                alt = pfad.read_bytes() if pfad.exists() else None
                if alt != neu.encode("utf-8"):
                    pfad.write_bytes(neu.encode("utf-8"))
                    geaendert.append(name)
        status = "❌" if p.fehler else ("⚠️" if p.hinweise else "✅")
        zahlen = ", ".join(f"{v} {k}" for k, v in getattr(p, "zahlen", {}).items())
        print(f"{status} {region}: {zahlen}" + (f" · geändert: {', '.join(geaendert)}" if geaendert else ""))
        bericht.append(f"**{status} `{region}`** – {zahlen or 'nicht gelesen'}"
                       + (f" · geänderte CSV: {', '.join(f'`{g}`' for g in geaendert)}" if geaendert else ""))
        for f in p.fehler:
            print("   ✗", f)
            bericht.append(f"- ❌ {f}")
        for h in p.hinweise:
            print("   ·", h)
            bericht.append(f"- {h}")
        bericht.append("")
        fehler_gesamt += len(p.fehler)
    if args.bericht:
        pathlib.Path(args.bericht).write_text("\n".join(bericht) + "\n", encoding="utf-8")
    sys.exit(1 if fehler_gesamt else 0)


if __name__ == "__main__":
    main()
