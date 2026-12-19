# Inhalte pflegen (Excel)

Module, Kurse, Fachgebiete und Termine der Website werden in **einer Excel-Datei je Sprachregion**
gepflegt. Jede Datei enthält nur Inhalte in der Sprache ihrer Region:

| Datei | Region | Sprache | erscheint unter |
|---|---|---|---|
| `de/inhalte.xlsx` | Deutschschweiz | Deutsch | `/de/` |
| `fr/inhalte.xlsx` | Romandie | Französisch | `/fr/` |
| `it/inhalte.xlsx` | Ticino | Italienisch | `/it/` |

Die Regionen sind vollständig getrennt: Ein Termin in `de/inhalte.xlsx` erscheint nur auf den
deutschsprachigen Seiten. Soll ein Anlass in mehreren Regionen erscheinen, wird er in jeder
Region-Datei eingetragen (in der jeweiligen Sprache).

## Welche Inhalte kommen woher?

| Inhalt auf der Website | Quelle | Wer ändert es |
|---|---|---|
| Module, Kurse, Preise, Lektionen, Fachgebiete | `inhalte.xlsx` der Region (Blätter Module, Kurse, Fachgebiete) | Sekretariat/Schulleitung der Region, per Pull Request |
| Termine, Kalender, Highlights, «Nächste Veranstaltungen» | `inhalte.xlsx`, Blatt «Termine» (künftig evtl. aus der Schulplanung auf OneDrive) | Sekretariat der Region |
| Team und Kontaktangaben der Personen | `inhalte.xlsx`, Blatt «Team» | Geschäftsleitung |
| Regionale Sekretariate (Footer, Kontaktseite) | `SEKRETARIAT` in `_build/build_regions.py` | Entwicklung |
| Feste Seitentexte (Lehrgang, Regeln, Über uns …) | `_build/build.py` (DE) + `_build/translate_data.py` (FR/IT) | Entwicklung |
| Datenschutzerklärung, Impressum | `_build/datenschutz/` und `_build/impressum/` (je eine Datei pro Sprache) | Entwicklung, nach Freigabe |
| Teilnahmebedingungen, Antrag Gleichwertigkeit (PDF) | `assets/dokumente/` (DE und FR) | Datei mit gleichem Namen ersetzen |
| Prüfungsordnung, Wegleitung, QSK, Prüfungsportal | Websites des Trägervereins (verlinkt, je Sprache) | Trägerverein / QSK |
| Anmeldeformular | Microsoft Forms (Microsoft 365 von BIZ Geo, DE/FR/IT/EN) | Sekretariat in Microsoft Forms |
| Frage-Bot | wird beim Build automatisch aus den Seiten erzeugt | – |

## Ablauf

1. **Aktuelle Datei holen:** auf GitHub `_source/daten/<region>/inhalte.xlsx` öffnen → «Download raw file».
   Immer mit der Datei aus dem Repo arbeiten, nicht mit einer alten Kopie.
2. **In Excel ändern und speichern** (als `.xlsx`, Name unverändert `inhalte.xlsx`).
3. **Hochladen:** auf GitHub in den Ordner `_source/daten/<region>/` wechseln → «Add file» →
   «Upload files» → Datei hineinziehen → «Create a new branch … and start a pull request» → «Propose changes»
   → «Create pull request».
4. **Prüfung abwarten (1–2 Min.):** Die Action «Inhalte aus Excel übernehmen» prüft die Datei, erzeugt
   die CSV-Dateien, committet sie in den Pull Request und schreibt einen Bericht als Kommentar
   (✅ ok · ⚠️ Hinweise · ❌ Fehler). Bei ❌ die Excel-Datei korrigieren und erneut in **denselben** Branch
   hochladen.
5. **Kontrollieren und mergen:** Im Tab «Files changed» sind die Änderungen in den CSV-Dateien Zeile
   für Zeile sichtbar. Passt alles → «Merge pull request». Die Website ist wenige Minuten später live.

Die Website wird ausserdem jede Nacht neu gebaut – vergangene Termine verschwinden dadurch von selbst.

## Aufbau der Excel-Datei

Blatt «Anleitung» enthält die Kurzfassung. **Blattnamen und Spaltentitel (Zeile 1) nicht ändern**;
die Spaltentitel bleiben in allen Regionen deutsch. Dunkle Spaltentitel = Pflichtfelder.

### Blatt «Module»
| Spalte | Beispiel | Hinweis |
|---|---|---|
| Code | `B1` | z. B. B1–B5/S1–S8 (DE), B1–B5/S1–S10 (FR), O1–O5/F1–F9 (IT); bestimmt die Seite `modul-b1.html` |
| Titel | `Persönliche Kompetenzen` | |
| Modultyp | `Basismodul` / `Wahlmodul` (FR `Module de base` / `Module à choix`, IT `Modulo obbligatorio` / `Modulo facoltativo`) | |
| Lektionen | `68` | Zahl; leer = wird auf der Modulseite weggelassen |
| Kosten CHF | `1600` | Zahl (auch «CHF 1'600.-» wird erkannt) |
| Kurzbeschreibung | | ein Satz unter dem Modultitel |
| Kompetenzen | | **eine Angabe pro Zeile** (Zeilenumbruch in der Zelle: Alt+Enter, Mac: ctrl+option+Enter) |
| Voraussetzungen | | eine Angabe pro Zeile |
| Bild | `S3` | Eyecatcher-Motiv aus `assets/eyecatcher/` (B1–B5 greige für Basis-, S1–S8 navy für Wahlmodule; zusätzlich `B1n` und `B5n` = B1/B5 in Navy für Wahlmodule, z. B. Datenbanken); leer = gleich wie der Code, Gross-/Kleinschreibung egal. Nötig, wenn Code und Thema nicht zum Motiv passen (z. B. FR S1 Gestion du territoire → `S3`) |
| Modulseite (Quelle) | | nur zur Information |

### Blatt «Kurse»
| Spalte | Hinweis |
|---|---|
| Modul | `B1` oder `B1 Persönliche Kompetenzen`; leer bei Kursen ausserhalb der Module |
| Fachgebiet | ID aus dem Blatt «Fachgebiete» (z. B. `gis`); nur Kurse **mit Fachgebiet** erscheinen im Kursangebot (Weiterbildung) |
| Kurstitel | Pflicht. Kurse mit Modul erscheinen auf der Modulseite in der Reihenfolge der Zeilen; das Kursangebot wird alphabetisch sortiert |
| Beschreibung, Voraussetzungen, Ziel, Inhalt | Kursdetails (werden übernommen, auf der Website noch nicht angezeigt) |
| Unterrichtszeit (Lektionen), Kurskosten | Zahl wird übernommen (`24 (3 Tage)` → 24, `CHF 950.-` → 950) |
| Kursseite (Quelle), Bemerkung | nur zur Information |

### Blatt «Fachgebiete»
`ID` (kurzer Schlüssel, z. B. `gis`), `Titel`, `Beschreibung`.

### Blatt «Termine»
| Spalte | Beispiel | Hinweis |
|---|---|---|
| Datum | `22.10.2026` | Pflicht; als Datum eingeben |
| Bis | `24.10.2026` | nur bei mehrtägigen Anlässen |
| Zeit | `08:30 – 16:30` oder `ganztägig` | ohne «Uhr»; wird je Sprache formatiert (FR `08h30`) |
| Ort | `PH Zürich` | in der Sprache der Region |
| Typ | Auswahlliste: DE `Unterricht`, `Kurs`, `Prüfung`, `Anlass`, `Frist`, `Highlight` · FR `Enseignement`, `Cours`, `Examen`, `Événement`, `Délai`, `Temps fort` · IT `Lezione`, `Corso`, `Esame`, `Evento`, `Scadenza`, `Highlight` | Pflicht |
| Klasse | `S8-26` | optional; bei Kursen als «Kurs S8-26» angezeigt |
| Modul | `S8` | optional; Eyecatcher-Bild bei «Aktuelle Kurse» |
| Partner | `FHNW` | optional; «Partner · FHNW» auf der Highlight-Kachel |
| Startseite | `ja` | Termin erscheint auf der Startseite (max. 5; Highlights mit `ja` haben dort Vorrang) |
| Highlight | `ja` | Kachel unter «Highlights»; gleiche Titel werden zu einer Kachel mit allen Daten zusammengefasst |
| Titel | | Pflicht |
| Text | | Beschreibung auf der Highlight-Kachel (optional) |

Vergangene Termine werden nicht angezeigt und dürfen stehen bleiben. «Aktuelle Kurse» (Weiterbildung)
zeigt die nächsten drei Termine vom Typ Kurs. Ohne kommende Termine erscheint ein Hinweis
(«Aktuell sind keine Termine eingetragen.»).

### Blatt «Team»
| Spalte | Beispiel | Hinweis |
|---|---|---|
| Gruppe | `Geschäftsleitung` | Pflicht; Personen derselben Gruppe erscheinen zusammen, Gruppen in der Reihenfolge ihres ersten Auftretens |
| Name | `Franziska André` | Pflicht; die Initialen erscheinen im Kreis (keine Fotos) |
| Funktion | `Schulsekretariat` | Pflicht |
| E-Mail | `franziska.andre@biz-geo.ch` | freiwillig – nur mit Einverständnis der Person |
| Telefon | `+41 78 674 13 77` | freiwillig – nur mit Einverständnis der Person |

Die Reihenfolge der Zeilen ist die Reihenfolge auf der Seite «Über uns».

## Die CSV-Dateien

`module.csv`, `fachgebiete.csv`, `kursangebot.csv`, `veranstaltungen.csv`, `kurse.csv` und `team.csv` in jedem
Region-Ordner werden **automatisch aus `inhalte.xlsx` erzeugt** und vom Website-Build gelesen.
**Nicht von Hand ändern** – sie werden beim nächsten Import überschrieben. Sie dienen dazu, Änderungen
im Pull Request nachvollziehbar zu machen.

Lokal (mit Python und `openpyxl`, Installation: `python3 -m pip install openpyxl`):

```bash
python3 _source/_build/xlsx_import.py            # alle Regionen: prüfen + CSV schreiben
python3 _source/_build/xlsx_import.py --pruefen  # nur prüfen
cd _source && ./build.sh                         # Vorschau nach _source/_site/
```
