# BIZ Geo – Website (chbizgeo-website)

Statische, mehrsprachige Website für das **Bildungszentrum Geomatik Schweiz (BIZ Geo)**,
Domain künftig **biz-geo.ch** (vormals geo-education.ch). Veröffentlichung über **GitHub Pages**
per GitHub Action (`.github/workflows/pages.yml`, Pages-Quelle «GitHub Actions»).
Remote: `BIZ-Geo/chbizgeo-website`.

## WICHTIG: Quelle vs. Ausgabe

- **`_source/`** – die **einzige Quelle**: deutsche Quellseiten, Build-Pipeline (`_build/`),
  Übersetzungstabelle und die gepflegten Inhalte je Sprachregion (`daten/<region>/inhalte.xlsx`,
  daraus erzeugt `daten/<region>/*.csv`). Hier wird entwickelt.
- **`_source/_site/`** – die **generierte Ausgabe** (`index.html` + `de/ fr/ it/`). Nicht im Repo
  (`.gitignore`), wird bei jedem Build geleert und neu geschrieben. **Niemals von Hand bearbeiten.**
- Im Repo liegt **kein Build-Output** mehr; es gibt keine `de/ fr/ it/` und keine `index.html` an der Wurzel.

> Faustregel: **Immer in `_source/` ändern** (Inhalte in `_source/daten/<region>/inhalte.xlsx`), per PR
> einreichen – die Actions erzeugen die CSV, bauen und veröffentlichen.

## Bauen & Veröffentlichen

**Live geht, was die Action baut.** `.github/workflows/pages.yml` übernimmt zuerst die Excel-Inhalte
(`xlsx_import.py`, bricht bei Fehlern ab), baut dann in CI frisch aus `_source/` (`./build.sh`) und lädt
`_source/_site/` als Pages-Artefakt hoch. Auslöser:
- täglich 01:15 UTC – damit **vergangene Termine** aus dem Kalender verschwinden,
- jeder Push auf `main`, der `_source/**` ändert (auch CSV-Änderungen direkt im Browser auf GitHub),
- manuell: Actions → «Website bauen und veröffentlichen» → Run workflow.

Die Action committet nichts; der Branch-Schutz auf `main` (Änderungen per PR) bleibt unberührt.

**Excel-Import im PR:** `.github/workflows/inhalte-import.yml` läuft bei jedem PR, der eine
`inhalte.xlsx` (oder `xlsx_import.py`) ändert: prüft die Datei, erzeugt die CSV, macht einen Testbuild,
committet die CSV in den PR-Branch und schreibt einen Prüfbericht als PR-Kommentar; bei Fehlern schlägt er fehl.

**Lokale Vorschau** (optional, z. B. vor einem PR):

```bash
cd _source
./build.sh                                              # baut nach _source/_site/
python3 -m http.server 8765 --directory _site           # http://localhost:8765
```

`build.sh` setzt `BIZGEO_SITE=_source/_site`; `build_regions.py` leert diesen Ordner vor dem Bauen –
deshalb `BIZGEO_SITE` nie auf einen anderen Ordner (schon gar nicht die Repo-Wurzel) zeigen lassen.

### Build-Pipeline (`_source/_build/`)

| Skript | Zweck |
|---|---|
| `build_regions.py` | **Hauptskript.** Baut Root-Picker + `de/ fr/ it/` nach `_source/_site/`. Für jede Region (fr, it, de – DE zuletzt) ruft es `build.py` und `build_modules.py` mit `BIZGEO_REGION=<region>` auf, kopiert `assets/`, übersetzt die festen Seitentexte (FR/IT), setzt das regionale Sekretariat (`SEKRETARIAT`) und ein kürzeres IT-Menülabel (`NAV_KURZ`). Danach je Region den Frage-Bot-Index (`chatbot.py`) sowie `404.html`, `sitemap.xml`, `robots.txt`. Meldet je Region die Anzahl Module/Kurse/Termine und am Ende unübersetzte DE-Reste. |
| `build.py` | Hauptseiten aus Inline-DE-HTML (fachausweis, weiterbildung, veranstaltungen, ueber-uns, anmeldung, kontakt, datenschutz und impressum – deren Text je Sprache in `_build/datenschutz/` bzw. `_build/impressum/{de,fr,it}.html`). Externe Links (Prüfungsordnung, Wegleitung, QSK, Portal, SBFI, Ferienplan) als Konstanten oben; `DOKUMENTE` ersetzt sie für FR/IT durch die Fassung der Region. Füllt ausserdem die `<!-- DATEN:… -->`-Bereiche der Quell-`index.html` (Module, Termine, Highlights) mit den Inhalten der Region. |
| `build_modules.py` | 13 Modul-Detailseiten `modul-b1…s8.html` aus `daten/<region>/module.csv`. |
| `chatbot.py` | Frage-Bot je Region: Oberfläche, Vorschläge und Kurzantworten (DE/FR/IT) plus Suchindex aus den **übersetzten** Seiten inkl. Modulseiten → `<region>/assets/search-index.json`. Sekretariat, Modulcodes und Anzahl Fachgebiete kommen aus den Daten der Region. |
| `xlsx_import.py` | Prüft `daten/<region>/inhalte.xlsx` (Blätter Module, Kurse, Fachgebiete, Termine, Team) und schreibt daraus `team.csv`, `module.csv`, `fachgebiete.csv`, `kursangebot.csv`, `veranstaltungen.csv`, `kurse.csv` (alle Kursdetails). Exit 1 bei Fehlern; `--pruefen`, `--region`, `--bericht`. Braucht `openpyxl`. |
| `daten.py` | Liest `_source/daten/<region>/*.csv` (Region aus `BIZGEO_REGION`), formatiert Daten/Zeiten in der Sprache der Region, blendet vergangene Termine aus; enthält die Textbausteine (`TEXT`), die mit CSV-Inhalten kombiniert werden. |
| `translate_data.py` | **Übersetzungstabelle** `TRIPLES = [(DE, FR, IT), …]` für die festen Seitentexte. |
| `hero_gelaende.py` | Einmalig lokal (numpy, Pillow): erzeugt `assets/hero-gelaende.svg` (Höhenlinienkarte im Hero der Startseite) und `assets/vorschau.png` (Link-Vorschau). Ergebnis committen. |
| `assemble_single.py` u. a. | Hilfsskripte (eingebettete Präsentationsdatei, Höhenlinien, Varianten). |

## Inhalte aus Excel → CSV (`_source/daten/<region>/`)

Module (Beschreibungen, Kompetenzen, Voraussetzungen, Kurse, Lektionen, Preise), Kursdetails,
Fachgebiete und Veranstaltungskalender werden **in einer Excel-Datei je Sprachregion gepflegt**:
`daten/de/inhalte.xlsx` (Deutschschweiz), `daten/fr/inhalte.xlsx` (Romandie), `daten/it/inhalte.xlsx`
(Ticino), jeweils mit den Blättern «Module», «Kurse», «Fachgebiete», «Termine» (+ «Anleitung»).
Jede Datei ist **einsprachig** (Sprache der Region); Blattnamen und Spaltentitel sind überall gleich
(deutsch). Ablauf und Spalten in **`_source/daten/README.md`**.

- **Die CSV-Dateien** (`module.csv`, `fachgebiete.csv`, `kursangebot.csv`, `veranstaltungen.csv`,
  `kurse.csv`) sind **generiert** (`xlsx_import.py`) und der Input für den Build – **nie von Hand
  ändern**, sondern immer die `inhalte.xlsx` und dann importieren. Format: Semikolon, UTF-8 mit BOM,
  Listen mit ` | `, Datum `TT.MM.JJJJ`.
- **Jede Region hat ihre eigene Modulstruktur** (Quelle: DE `Kurse_geo-education.xlsx`; FR/IT die alte
  Website): DE B1–B5 + S1–S8, FR B1–B5 + S1–S10 (andere Themen als DE!), IT O1–O5 + F1/F3/F4/F7/F8/F9.
  Modulseiten, Anzahlen («Fünf Basismodule, zehn Wahlmodule», Faktenleiste) und Sprachumschalter richten sich
  danach; fehlt eine Seite in einer anderen Region, führt der Umschalter zu deren `fachausweis.html`.
- **Eyecatcher** gibt es nur als B1–B5 (greige) und S1–S8 (navy). Die Spalte «Bild» im Blatt «Module» ordnet
  jedem Modul das thematisch passende Motiv zu (Basismodule ein B-, Wahlmodule ein S-Motiv – CD-Farbe!).
- `kurse.csv` enthält alle Kursdetails (Beschreibung, Ziel, Inhalt, Lektionen, Kosten); die Website
  zeigt sie noch nicht an.
- **Team** (Seite «Über uns»): Blatt «Team» → `team.csv`, gruppiert nach Spalte «Gruppe», Kacheln mit
  Initialen (weiss auf Navy) statt Fotos; E-Mail/Telefon nur, wo eingetragen.
- Bewusst **entfernt** (nicht wieder einbauen): Downloads der Schulplanung, «Offene Stellen»,
  Anmeldestatus auf der Anmeldeseite. Einen Anmeldehinweis gibt es nur sporadisch auf Wunsch.

- Die Regionen sind vollständig getrennt: Inhalte aus `daten/fr/` erscheinen nur unter `/fr/` usw.
  Es gibt keine Übersetzung der CSV-Inhalte zwischen den Regionen.
- **Vergangene Termine** blendet der Build aus (Stichtag = Build-Datum, Zeitzone Europe/Zurich).
  Ohne kommende Termine zeigt die Seite einen Hinweis («Aktuell sind keine Termine eingetragen.»).
- Die Bereiche zwischen `<!-- DATEN:x -->` und `<!-- /DATEN:x -->` in `_source/index.html` werden bei
  jedem Build überschrieben – dort nicht von Hand ändern.

## Übersetzung pflegen

- DE ist die Quelle. Übersetzt wird beim Bauen durch **randbündige Ersetzung** ganzer Textknoten
  (`>…<`) und der Attribute `alt/title/aria-label/content` – längste Schlüssel zuerst, damit z. B.
  „Basismodul" nie in „Basismodule" hineinragt.
- **Inhalte aus CSV** werden nicht übersetzt: jede Region hat ihre eigenen, einsprachigen Dateien.
  Textbausteine, die mit CSV-Inhalten kombiniert werden (z. B. «Modul B1», «Kurs S8-26», Datumsformat),
  stehen in `TEXT` bzw. den Formatfunktionen in `daten.py`.
- **Neue feste Seitentexte (im Code) ⇒ Zeile `(DE, FR, IT)` in `_source/_build/translate_data.py` ergänzen.**
- **Nicht übersetzt (bewusst):** BIZ Geo, QSK, FHNW, FME, GIS, BIM, XML, LFP3, LTOP, SIA, EFZ,
  Modulcodes (B1, S8-26), CHF-Beträge, Eigennamen/Adressen, Region-Namen im Root-Picker.
- **Festgelegte Fachbegriffe:** SBFI→SEFRI, ÖREB→RDPPF (FR)/RDPP (IT), DMAV→MD.MO/MD.MU,
  „eidg. Fachausweis"→„brevet fédéral"/„attestato professionale federale",
  „Lehrgang"→„cursus"/„ciclo di formazione", „Lektionen"→„leçons"/„lezioni".
- **Qualitätscheck** (nach dem Build, in `_source/_site/`): jeder Textknoten in FR/IT, der identisch
  zur DE-Fassung ist, deutet auf eine Lücke (Ausnahmen: sprachgleiche Begriffe wie Team, PDF, Tel.,
  Vision, Eigennamen).

## Corporate Design (verbindlich)

- Deep Geo Navy `#16202B` (primär), Secondary Navy `#2A3A4F`, Greige `#DCD9D2`.
- Logo-Rot `#C23726` **nur fürs Logo**, nie für UI/Text.
- Schrift **Segoe UI Regular** (Fallbacks Selawik/system-ui/Arial). **Schrift immer weiss auf Blau.**
- Header bleibt beim Scrollen fixiert, ohne graue Trennlinie. Höhenlinien (`assets/contours*.svg`)
  dezent im Hintergrund.
- Modulkacheln: Fläche in Motivfarbe (Basismodule Greige, Wahlmodule Secondary Navy), Eyecatcher
  kleiner/zentriert mit Rand in Logofarbe. Highlights-Kacheln tone-in-tone, ohne Kontur, weisse
  Schrift, Partner-Hinweis unten in der Kachel.

## Design-Entscheide (nicht umkehren)

Bewusst so gewählt (Team-Feedback) – nicht „verbessern", nur bei echten Defekten melden:
- Weisse Schrift auf blauem/Secondary-Navy-Hintergrund (Hausregel). Logo-Rot nur fürs Logo.
- Modulkachel = Fläche in Eyecatcher-Motivfarbe (Basis Greige, Wahl Secondary Navy);
  Eyecatcher klein/zentriert mit farbigem Rand. Kein Umfärben der Kacheln/Logos.
- Highlights-Kacheln tone-in-tone (Secondary Navy), ohne Kontur, weisse Schrift,
  Partner-Hinweis unten in der Kachel. Keine weissen Highlight-Kacheln.
- Verworfen: Editorial-Layout; Diagonal-Übergänge zwischen Sektionen (Scroll-Animation bleibt);
  Flaggen-Emojis + „Empfohlen"-Badge im Regionen-Picker.
- Fixierter Header ohne graue Trennlinie; dezente Höhenlinien im Hintergrund;
  Logo oben links nicht zu klein; Scroll-Cue sichtbar lassen.
- Hero der Startseite: ruhige Höhenlinienkarte (ein Bergmassiv von oben, wenige feine Linien, kleines
  Gipfeldreieck; kein Foto, kein Stockbild), rechts
  unten, nach links ins Navy auslaufend; Unterseiten behalten die Höhenlinien.

## Mehrregionen / Einstieg

Die generierte `_site/index.html` ist der trilinguale Picker (Deutschschweiz / Romandie / Ticino);
`site.js` merkt sich die zuletzt besuchte Region im `localStorage` (`bizgeo_region`, kein Cookie), der
Picker leitet Wiederkehrer dorthin weiter. Quelle: `ROOT_INDEX` in `build_regions.py`. Je Seite
`canonical` und hreflang (`x-default` → Picker bzw. `/de`). `404.html` (dreisprachig, absolute Links),
`sitemap.xml` und `robots.txt` entstehen beim Build aus `BASE`. `BASE` in `build_regions.py` steht auf
`…github.io/chbizgeo-website` → **zum Livegang auf `https://biz-geo.ch` umstellen.**

## `@claude` im Repo

`.github/workflows/claude.yml` ist eingerichtet: In einem Issue/PR-Kommentar `@claude …` schreiben,
dann arbeitet Claude in GitHub Actions am Repo und öffnet PRs.

## Offene To-dos

- Team: Kontaktangaben für die übrigen Personen ergänzen (nur mit Einverständnis); Fotos evtl. später.
- Termine/Highlights: künftig aus der Schulplanung auf OneDrive (Struktur und Zugriff in Abklärung).
- Regionale Sekretariate: `SEKRETARIAT` in `build_regions.py` setzt Footer und Kontaktseite je Region
  (Romandie: Loane Berset, Hauterive NE – bewusst ohne Strasse/Telefon; Ticino: Ladina Rauch, Bellinzona).
- Ticino: Lektionen der IT-Module fehlen auf der alten Seite; im IT-Kalender steht erst ein Termin.
- Fachausweis-Seite FR/IT: Kursort («Zürich oder Zug»), Start im August und Ferienplan Zürich sind
  noch die Deutschschweizer Angaben (offene Frage an die Regionen).
- Ferienplan-Link (BBZH-PDF 2026–2028) in `build.py` → `FERIENPLAN` vor Sommer 2028 erneuern.
- Navigation: volle Menüleiste ab 1261 px, darunter Burgermenü (`@media (max-width: 1260px)`);
  neue/längere Menüpunkte im Browser in allen drei Sprachen prüfen (IT ist am längsten).
- Eigene PDFs liegen in `_source/assets/dokumente/` (Teilnahmebedingungen, Antrag Gleichwertigkeit; DE und FR,
  IT verlinkt DE). Sprachzuordnung in `DOKUMENTE` in `build.py`. Neue Fassung: Datei gleichen Namens ersetzen.
  Die Teilnahmebedingungen nennen noch geo-education.ch → beim Domainwechsel aktualisieren.
- Livegang: `BASE`/hreflang auf biz-geo.ch. Datenschutzerklärung (Entwurf in `_build/datenschutz/`) fachlich
  prüfen lassen und anpassen, wenn neue Dienste dazukommen (Cookies, Analyse, Newsletter, eingebettete Inhalte).

## Konventionen für Claude Code

1. Nur in `_source/` arbeiten – `_source/_site/` ist Build-Ausgabe und nicht im Repo.
2. Inhalte (Module, Kurse, Termine, Preise) in `_source/daten/<region>/inhalte.xlsx` ändern und mit
   `python3 _build/xlsx_import.py` die CSV erzeugen – nicht im Code und nicht direkt in den CSV;
   immer in der richtigen Region (de/fr/it) und in deren Sprache. Neue feste
   Seitentexte immer mit FR/IT in `translate_data.py` nachziehen.
3. Vor dem PR `./build.sh` ausführen und Übersetzungscheck ansehen; veröffentlicht wird nach dem
   Merge automatisch durch die Action.
4. CD und die **Design-Entscheide** strikt einhalten (weisse Schrift auf Blau; Rot nur Logo).
